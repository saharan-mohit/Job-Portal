package com.jobportal.model;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;
import org.springframework.data.annotation.Id;
import org.springframework.data.relational.core.mapping.Table;

import java.time.LocalDateTime;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
@Table("jobs")
public class Job {
    @Id
    private Long id;
    private String title;
    private String company;
    private String location;
    private String description;
    private String requirements;
    private String source;
    private String sourceUrl;
    private String applicationType;
    private String status;
    private String estimatedSalary;
    private Double relevanceScore;
    private LocalDateTime createdAt;
}
