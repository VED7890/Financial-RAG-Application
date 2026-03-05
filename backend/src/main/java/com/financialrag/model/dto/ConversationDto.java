package com.financialrag.model.dto;

import lombok.*;
import java.time.LocalDateTime;
import java.util.List;

@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class ConversationDto {

    private String id;
    private String title;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;
    private List<MessageDto> messages;

    @Getter
    @Setter
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    public static class MessageDto {
        private String id;
        private String role;
        private String content;
        private String sources;
        private LocalDateTime timestamp;

        @Builder.Default
        private double confidence = 0.0;

        @Builder.Default
        private String confidenceLabel = "";

        private String chunksPreviewJson;
    }
}
