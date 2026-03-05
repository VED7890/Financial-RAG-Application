package com.financialrag.controller;

import com.financialrag.service.AiServiceClient;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api")
public class IngestionController {

    private final AiServiceClient aiServiceClient;

    public IngestionController(AiServiceClient aiServiceClient) {
        this.aiServiceClient = aiServiceClient;
    }

    @PostMapping("/ingest")
    public ResponseEntity<Map<String, Object>> triggerIngestion() {
        Map<String, Object> result = aiServiceClient.triggerIngestion();
        return ResponseEntity.ok(result);
    }

    @GetMapping("/documents/stats")
    public ResponseEntity<Map<String, Object>> getDocumentStats() {
        return ResponseEntity.ok(aiServiceClient.getDocumentStats());
    }

    @GetMapping("/documents")
    public ResponseEntity<Map<String, Object>> getDocuments() {
        return ResponseEntity.ok(aiServiceClient.getDocuments());
    }
}
