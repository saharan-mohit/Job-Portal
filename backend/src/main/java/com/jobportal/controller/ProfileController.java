package com.jobportal.controller;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.web.bind.annotation.*;

import org.springframework.core.io.Resource;
import org.springframework.core.io.UrlResource;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.http.codec.multipart.FilePart;
import reactor.core.publisher.Mono;
import reactor.core.scheduler.Schedulers;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@RestController
@RequestMapping("/api/profile")
@CrossOrigin(origins = "http://localhost:5173")
public class ProfileController {

    private final ObjectMapper objectMapper = new ObjectMapper();

    private String getProjectRoot() {
        String root = System.getProperty("user.dir");
        if (root.endsWith("/backend")) {
            root = root.substring(0, root.length() - 8);
        }
        return root;
    }

    @GetMapping("/questions")
    public List<Map<String, Object>> getPendingQuestions() {
        try {
            Path path = Paths.get(getProjectRoot() + "/data/pending_questions.json");
            if (Files.exists(path)) {
                String content = Files.readString(path);
                if (!content.trim().isEmpty()) {
                    return objectMapper.readValue(content, new TypeReference<List<Map<String, Object>>>() {});
                }
            }
        } catch (Exception e) {
            e.printStackTrace();
        }
        return new ArrayList<>();
    }

    @PostMapping("/questions")
    public Map<String, String> answerQuestion(@RequestBody Map<String, String> payload) {
        String question = payload.get("question");
        String answer = payload.get("answer");

        if (question == null || answer == null) {
            throw new IllegalArgumentException("Question and answer are required");
        }

        try {
            // 1. Add to master_profile.json
            Path profilePath = Paths.get(getProjectRoot() + "/data/master_profile.json");
            Map<String, Object> profile = new HashMap<>();
            if (Files.exists(profilePath)) {
                profile = objectMapper.readValue(Files.readString(profilePath), new TypeReference<Map<String, Object>>() {});
            }
            
            Map<String, Object> customAnswers = (Map<String, Object>) profile.computeIfAbsent("custom_answers", k -> new HashMap<String, Object>());
            customAnswers.put(question, answer);
            
            Files.writeString(profilePath, objectMapper.writerWithDefaultPrettyPrinter().writeValueAsString(profile));

            // 2. Remove from pending_questions.json
            Path pendingPath = Paths.get(getProjectRoot() + "/data/pending_questions.json");
            if (Files.exists(pendingPath)) {
                List<Map<String, Object>> pending = objectMapper.readValue(Files.readString(pendingPath), new TypeReference<List<Map<String, Object>>>() {});
                pending = pending.stream()
                        .filter(q -> !question.equals(q.get("question")))
                        .collect(Collectors.toList());
                Files.writeString(pendingPath, objectMapper.writerWithDefaultPrettyPrinter().writeValueAsString(pending));
            }

            Map<String, String> response = new HashMap<>();
            response.put("status", "success");
            return response;
        } catch (Exception e) {
            e.printStackTrace();
            throw new RuntimeException("Failed to save answer");
        }
    }

    @GetMapping("/resume")
    public ResponseEntity<Resource> downloadResume() {
        try {
            Path path = Paths.get(getProjectRoot() + "/data/resume.pdf");
            if (!Files.exists(path)) {
                return ResponseEntity.notFound().build();
            }
            Resource resource = new UrlResource(path.toUri());
            return ResponseEntity.ok()
                    .contentType(MediaType.APPLICATION_PDF)
                    .header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"resume.pdf\"")
                    .body(resource);
        } catch (Exception e) {
            e.printStackTrace();
            return ResponseEntity.internalServerError().build();
        }
    }

    @PostMapping("/resume")
    public Mono<ResponseEntity<Map<String, String>>> uploadResume(@RequestPart("file") FilePart file) {
        Map<String, String> response = new HashMap<>();
        try {
            Path directory = Paths.get(getProjectRoot() + "/data");
            if (!Files.exists(directory)) {
                Files.createDirectories(directory);
            }
            
            Path path = directory.resolve("resume.pdf");
            
            return file.transferTo(path)
                .then(Mono.fromCallable(() -> {
                    // Trigger parsing in background
                    Mono.fromRunnable(() -> {
                        try {
                            String projectRoot = getProjectRoot();
                            String venvPath = projectRoot + "/scripts/python/venv/bin/python3";
                            String scriptPath = projectRoot + "/scripts/python/parse_resume.py";
                            ProcessBuilder pb = new ProcessBuilder(venvPath, scriptPath);
                            pb.directory(new File(projectRoot + "/scripts/python"));
                            pb.inheritIO();
                            Process p = pb.start();
                            p.waitFor();
                        } catch (Exception e) {
                            e.printStackTrace();
                        }
                    }).subscribeOn(Schedulers.boundedElastic()).subscribe();

                    response.put("status", "success");
                    response.put("message", "Resume uploaded successfully");
                    return ResponseEntity.ok(response);
                }))
                .onErrorResume(e -> {
                    e.printStackTrace();
                    response.put("error", "Failed to upload resume");
                    return Mono.just(ResponseEntity.internalServerError().body(response));
                });
        } catch (Exception e) {
            e.printStackTrace();
            response.put("error", "Failed to setup upload");
            return Mono.just(ResponseEntity.internalServerError().body(response));
        }
    }
}
