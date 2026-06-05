package com.jobportal.controller;

import com.jobportal.model.Job;
import com.jobportal.service.JobService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

@RestController
@RequestMapping("/api/jobs")
@RequiredArgsConstructor
public class JobController {
    private final JobService jobService;

    @GetMapping
    public Flux<Job> getJobs() {
        return jobService.getAllJobs();
    }

    @PostMapping("/fetch")
    public Flux<Job> fetchJobs(@RequestParam(defaultValue = "mock") String source, @RequestParam(required = false) String keywords) {
        return jobService.fetchJobsFromExternalSource(source, keywords);
    }

    @PostMapping("/batch")
    public Flux<Job> createJobs(@RequestBody java.util.List<Job> jobs) {
        return jobService.createJobs(jobs);
    }

    @PostMapping("/{id}/generate")
    public Mono<String> generateApplication(@PathVariable Long id) {
        return jobService.generateApplication(id);
    }

    @PostMapping("/{id}/apply")
    public Mono<Job> autoApply(@PathVariable Long id) {
        return jobService.autoApply(id);
    }
}
