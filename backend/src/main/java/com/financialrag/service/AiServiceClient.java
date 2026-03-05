package com.financialrag.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.util.Map;

@Service
public class AiServiceClient {

    private static final Logger log = LoggerFactory.getLogger(AiServiceClient.class);

    private final RestTemplate restTemplate;
    private final ObjectMapper objectMapper;

    @Value("${ai.service.base-url}")
    private String aiServiceBaseUrl;

    public AiServiceClient(RestTemplate restTemplate, ObjectMapper objectMapper) {
        this.restTemplate = restTemplate;
        this.objectMapper = objectMapper;
    }

    /**
     * Send a query to the Python AI service's RAG pipeline.
     */
    public Map<String, Object> queryRag(String query) {
        String url = aiServiceBaseUrl + "/ai/query";
        log.info("[AI-CLIENT] Sending query to AI service: {}", query);

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);

        Map<String, Object> body = Map.of("query", query);
        HttpEntity<Map<String, Object>> request = new HttpEntity<>(body, headers);

        try {
            ResponseEntity<String> response = restTemplate.postForEntity(url, request, String.class);
            JsonNode json = objectMapper.readTree(response.getBody());

            String sourcesStr = "";
            if (json.has("sources") && !json.get("sources").isNull()) {
                sourcesStr = objectMapper.writeValueAsString(json.get("sources"));
            }

            java.util.List<Map<String, Object>> chunksPreview = new java.util.ArrayList<>();
            if (json.has("chunks_preview") && json.get("chunks_preview").isArray()) {
                for (JsonNode chunk : json.get("chunks_preview")) {
                    chunksPreview.add(objectMapper.convertValue(chunk, Map.class));
                }
            }

            return Map.of(
                    "answer", json.has("answer") ? json.get("answer").asText() : "No answer generated",
                    "sources", sourcesStr,
                    "status", json.has("status") ? json.get("status").asText() : "success",
                    "confidence", json.has("confidence") ? json.get("confidence").asDouble() : 0.0,
                    "confidenceLabel", json.has("confidence_label") ? json.get("confidence_label").asText() : "low",
                    "chunksPreview", chunksPreview);
        } catch (Exception e) {
            log.error("[AI-CLIENT] Error calling AI service: {}", e.getMessage());
            return Map.of(
                    "answer", "Error communicating with AI service: " + e.getMessage(),
                    "sources", "",
                    "status", "error",
                    "confidence", 0.0,
                    "confidenceLabel", "low",
                    "chunksPreview", java.util.List.of());
        }
    }

    /**
     * Trigger document ingestion on the Python AI service.
     */
    public Map<String, Object> triggerIngestion() {
        String url = aiServiceBaseUrl + "/ai/ingest";
        log.info("[AI-CLIENT] Triggering ingestion...");

        try {
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            HttpEntity<String> request = new HttpEntity<>("{}", headers);

            ResponseEntity<String> response = restTemplate.postForEntity(url, request, String.class);
            return objectMapper.readValue(response.getBody(), Map.class);
        } catch (Exception e) {
            log.error("[AI-CLIENT] Ingestion error: {}", e.getMessage());
            return Map.of("error", e.getMessage());
        }
    }

    /**
     * Get document statistics from the Python AI service.
     */
    public Map<String, Object> getDocumentStats() {
        String url = aiServiceBaseUrl + "/ai/documents/stats";
        try {
            ResponseEntity<String> response = restTemplate.getForEntity(url, String.class);
            return objectMapper.readValue(response.getBody(), Map.class);
        } catch (Exception e) {
            log.error("[AI-CLIENT] Stats error: {}", e.getMessage());
            return Map.of("error", e.getMessage());
        }
    }

    /**
     * List all ingested documents from the Python AI service.
     */
    public Map<String, Object> getDocuments() {
        String url = aiServiceBaseUrl + "/ai/documents";
        try {
            ResponseEntity<String> response = restTemplate.getForEntity(url, String.class);
            return objectMapper.readValue(response.getBody(), Map.class);
        } catch (Exception e) {
            log.error("[AI-CLIENT] Documents error: {}", e.getMessage());
            return Map.of("error", e.getMessage());
        }
    }

    /**
     * Check if the Python AI service is healthy.
     */
    public boolean isHealthy() {
        try {
            String url = aiServiceBaseUrl + "/ai/health";
            ResponseEntity<String> response = restTemplate.getForEntity(url, String.class);
            return response.getStatusCode().is2xxSuccessful();
        } catch (Exception e) {
            return false;
        }
    }
}
