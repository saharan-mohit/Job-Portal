package com.jobportal.repository;

import com.jobportal.model.Job;
import org.springframework.data.repository.reactive.ReactiveCrudRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface JobRepository extends ReactiveCrudRepository<Job, Long> {
    reactor.core.publisher.Mono<Boolean> existsByCompanyAndTitle(String company, String title);
}
