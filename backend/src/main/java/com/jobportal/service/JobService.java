package com.jobportal.service;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.jobportal.model.Job;
import com.jobportal.repository.JobRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;
import reactor.core.scheduler.Schedulers;

import java.time.LocalDateTime;
import java.util.List;

@Service
@RequiredArgsConstructor
public class JobService {
    private final JobRepository jobRepository;
    private final ObjectMapper objectMapper = new ObjectMapper();

    public Flux<Job> getAllJobs() {
        return jobRepository.findAll();
    }

    public Mono<Job> createJob(Job job) {
        if (job.getCreatedAt() == null) {
            job.setCreatedAt(LocalDateTime.now());
        }
        if (job.getStatus() == null) {
            job.setStatus("PENDING");
        }
        return jobRepository.save(job);
    }

    public Flux<Job> createJobs(List<Job> jobs) {
        return Flux.fromIterable(jobs)
                .flatMap(this::createJob);
    }

    public Flux<Job> fetchJobsFromExternalSource(String source, String keywords) {
        // Run the python scraper
        try {
            String projectRoot = System.getProperty("user.dir");
            // If running from backend/ folder, we might need to go up one level
            if (projectRoot.endsWith("/backend")) {
                projectRoot = projectRoot.substring(0, projectRoot.length() - 8);
            }
            final String finalProjectRoot = projectRoot;
            
            String venvPath = finalProjectRoot + "/scripts/python/venv/bin/python3";
            String scriptPath = finalProjectRoot + "/scripts/python/job_scraper.py";
            
            String finalKeywords = keywords;
            if (finalKeywords == null || finalKeywords.trim().isEmpty()) {
                // Generate keywords using AI
                String genScriptPath = finalProjectRoot + "/scripts/python/generate_keywords.py";
                ProcessBuilder pbGen = new ProcessBuilder(venvPath, genScriptPath);
                pbGen.directory(new java.io.File(finalProjectRoot + "/scripts/python"));
                Process pGen = pbGen.start();
                
                try (java.io.BufferedReader reader = new java.io.BufferedReader(new java.io.InputStreamReader(pGen.getInputStream()))) {
                    StringBuilder out = new StringBuilder();
                    String line;
                    while ((line = reader.readLine()) != null) {
                        out.append(line);
                    }
                    finalKeywords = out.toString().trim();
                }
                pGen.waitFor();
            }
            
            ProcessBuilder pb = new ProcessBuilder(venvPath, scriptPath, finalKeywords);
            pb.directory(new java.io.File(finalProjectRoot));
            pb.inheritIO();
            Process p = pb.start();
            p.waitFor();
            
            java.nio.file.Path path = java.nio.file.Paths.get(finalProjectRoot + "/scraped_jobs.json");
            if (java.nio.file.Files.exists(path)) {
                String content = java.nio.file.Files.readString(path);
                List<Job> jobs = objectMapper.readValue(content, new TypeReference<List<Job>>(){});
                
                return Flux.fromIterable(jobs)
                        .filterWhen(job -> jobRepository.existsByCompanyAndTitle(job.getCompany(), job.getTitle())
                                .map(exists -> !exists))
                        .collectList()
                        .flatMapMany(uniqueJobs -> {
                            if (uniqueJobs.isEmpty()) {
                                return Flux.empty();
                            }
                            
                            // Overwrite JSON with only unique jobs so batch_score_jobs.py doesn't score duplicates
                            try {
                                String uniqueContent = objectMapper.writerWithDefaultPrettyPrinter().writeValueAsString(uniqueJobs);
                                java.nio.file.Files.writeString(path, uniqueContent);
                            } catch (Exception e) {
                                e.printStackTrace();
                            }
                            
                            return createJobs(uniqueJobs).collectList().flatMapMany(savedJobs -> {
                    // Start background scoring process
                    Mono.fromRunnable(() -> {
                        try {
                            String batchScoreScriptPath = finalProjectRoot + "/scripts/python/batch_score_jobs.py";
                            ProcessBuilder pbScore = new ProcessBuilder(venvPath, batchScoreScriptPath);
                            pbScore.directory(new java.io.File(finalProjectRoot + "/scripts/python"));
                            pbScore.inheritIO();
                            Process pScore = pbScore.start();
                            pScore.waitFor();
                            
                            // Once done, read the updated JSON file
                            String scoredContent = java.nio.file.Files.readString(path);
                            List<Job> scoredJobs = objectMapper.readValue(scoredContent, new TypeReference<List<Job>>(){});
                            
                            // Update the jobs in the database
                            for (Job savedJob : savedJobs) {
                                for (Job scoredJob : scoredJobs) {
                                    if (savedJob.getTitle().equals(scoredJob.getTitle()) &&
                                        savedJob.getCompany().equals(scoredJob.getCompany()) &&
                                        scoredJob.getRelevanceScore() != null) {
                                        
                                        savedJob.setRelevanceScore(scoredJob.getRelevanceScore());
                                        if (scoredJob.getEstimatedSalary() != null) {
                                            savedJob.setEstimatedSalary(scoredJob.getEstimatedSalary());
                                        }
                                        jobRepository.save(savedJob).subscribe();
                                        break;
                                    }
                                }
                            }
                        } catch (Exception e) {
                            e.printStackTrace();
                        }
                    }).subscribeOn(Schedulers.boundedElastic()).subscribe();
                    
                    return Flux.fromIterable(savedJobs);
                });
                });
            }
        } catch (Exception e) {
            e.printStackTrace();
        }
        return Flux.empty();
    }

    public Mono<String> generateApplication(Long jobId) {
        return jobRepository.findById(jobId)
                .flatMap(job -> Mono.fromCallable(() -> {
                    try {
                        String projectRoot = System.getProperty("user.dir");
                        if (projectRoot.endsWith("/backend")) {
                            projectRoot = projectRoot.substring(0, projectRoot.length() - 8);
                        }
                        
                        String venvPath = projectRoot + "/scripts/python/venv/bin/python3";
                        String scriptPath = projectRoot + "/scripts/python/main_pipeline.py";

                        // Pass job details as arguments
                        ProcessBuilder pb = new ProcessBuilder(
                            venvPath, 
                            scriptPath, 
                            "--title", job.getTitle(),
                            "--company", job.getCompany(),
                            "--url", job.getSourceUrl()
                        );
                        
                        pb.directory(new java.io.File(projectRoot + "/scripts/python"));
                        pb.inheritIO();
                        Process p = pb.start();
                        int exitCode = p.waitFor();
                        
                        if (exitCode != 0) {
                            throw new RuntimeException("Python script failed with exit code " + exitCode);
                        }
                        
                        // Read the output JSON to get the relevance score
                        String companySafe = job.getCompany().replace(" ", "_");
                        String titleSafe = job.getTitle().replace(" ", "_");
                        String appId = companySafe + "_" + titleSafe;
                        java.nio.file.Path analysisPath = java.nio.file.Paths.get(projectRoot + "/scripts/python/applications/Analysis_" + appId + ".json");
                        
                        if (java.nio.file.Files.exists(analysisPath)) {
                            String content = java.nio.file.Files.readString(analysisPath);
                            java.util.Map<String, Object> analysisData = objectMapper.readValue(content, new com.fasterxml.jackson.core.type.TypeReference<java.util.Map<String, Object>>(){});
                            if (analysisData.containsKey("relevance_score")) {
                                Number score = (Number) analysisData.get("relevance_score");
                                job.setRelevanceScore(score.doubleValue());
                            }
                        }
                        
                        return job;
                    } catch (Exception e) {
                        throw new RuntimeException(e);
                    }
                }).subscribeOn(Schedulers.boundedElastic()))
                .flatMap(job -> {
                    // Update status to MATCHED after processing
                    job.setStatus("MATCHED");
                    return jobRepository.save(job)
                            .then(Mono.just("Match Analysis & Cover Letter generated for " + job.getCompany()));
                });
    }

    public Mono<Job> autoApply(Long jobId) {
        return jobRepository.findById(jobId)
                .flatMap(job -> {
                    job.setStatus("APPLYING");
                    return jobRepository.save(job);
                })
                .flatMap(job -> Mono.fromCallable(() -> {
                    try {
                        String projectRoot = System.getProperty("user.dir");
                        if (projectRoot.endsWith("/backend")) {
                            projectRoot = projectRoot.substring(0, projectRoot.length() - 8);
                        }
                        
                        String venvPath = projectRoot + "/scripts/python/venv/bin/python3";
                        String scriptPath = projectRoot + "/scripts/python/auto_apply.py";

                        ProcessBuilder pb = new ProcessBuilder(
                            venvPath, 
                            scriptPath, 
                            "--url", job.getSourceUrl(),
                            "--title", job.getTitle(),
                            "--company", job.getCompany()
                        );
                        
                        pb.directory(new java.io.File(projectRoot + "/scripts/python"));
                        
                        // We need to capture the output to see if it requires intervention
                        pb.redirectErrorStream(true);
                        Process p = pb.start();
                        
                        java.io.BufferedReader reader = new java.io.BufferedReader(new java.io.InputStreamReader(p.getInputStream()));
                        String line;
                        String finalStatus = "FAILED";
                        while ((line = reader.readLine()) != null) {
                            System.out.println("[AutoApply] " + line);
                            if (line.contains("STATUS: INTERVENTION_REQUIRED")) {
                                finalStatus = "INTERVENTION_REQUIRED";
                            } else if (line.contains("STATUS: MISSING_INFO")) {
                                finalStatus = "MISSING_INFO";
                            } else if (line.contains("STATUS: APPLIED")) {
                                finalStatus = "APPLIED";
                            }
                        }
                        
                        int exitCode = p.waitFor();
                        if (exitCode != 0 && finalStatus.equals("FAILED")) {
                            System.err.println("Python script failed with exit code " + exitCode);
                        }
                        
                        job.setStatus(finalStatus);
                        return job;
                    } catch (Exception e) {
                        job.setStatus("FAILED");
                        throw new RuntimeException(e);
                    }
                }).subscribeOn(Schedulers.boundedElastic()))
                .flatMap(jobRepository::save);
    }
}
