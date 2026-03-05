package com.financialrag.model.dto;

import lombok.*;
import java.util.List;
import java.util.Map;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class QueryResponse {

    private String answer;
    private String sources;
    private String conversationId;
    private String messageId;
    private String status;

    @Builder.Default
    private double confidence = 0.0;

    @Builder.Default
    private String confidenceLabel = "low";

    private List<Map<String, Object>> chunksPreview;
}
