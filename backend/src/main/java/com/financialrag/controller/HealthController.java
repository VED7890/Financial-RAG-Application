package com.financialrag.controller;

import com.financialrag.service.AiServiceClient;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
@RequestMapping("/api")
public class HealthController {

    private final AiServiceClient aiServiceClient;

    public HealthController(AiServiceClient aiServiceClient) {
        this.aiServiceClient = aiServiceClient;
    }

    @GetMapping("/health")
    public ResponseEntity<Map<String, Object>> healthCheck() {
        boolean aiHealthy = aiServiceClient.isHealthy();
        return ResponseEntity.ok(Map.of(
                "status", "healthy",
                "service", "spring-boot-backend",
                "aiService", aiHealthy ? "connected" : "disconnected"));
    }
}
