package com.financialrag.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.financialrag.model.dto.ConversationDto;
import com.financialrag.model.dto.QueryRequest;
import com.financialrag.model.dto.QueryResponse;
import com.financialrag.model.entity.ChatMessage;
import com.financialrag.model.entity.Conversation;
import com.financialrag.repository.ChatMessageRepository;
import com.financialrag.repository.ConversationRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Service
public class ChatService {

        private static final Logger log = LoggerFactory.getLogger(ChatService.class);

        private final ConversationRepository conversationRepo;
        private final ChatMessageRepository messageRepo;
        private final AiServiceClient aiServiceClient;
        private final ObjectMapper objectMapper;

        public ChatService(ConversationRepository conversationRepo,
                        ChatMessageRepository messageRepo,
                        AiServiceClient aiServiceClient,
                        ObjectMapper objectMapper) {
                this.conversationRepo = conversationRepo;
                this.messageRepo = messageRepo;
                this.aiServiceClient = aiServiceClient;
                this.objectMapper = objectMapper;
        }

        @Transactional
        public QueryResponse processQuery(QueryRequest request, String username) {
                Conversation conversation;
                if (request.getConversationId() != null && !request.getConversationId().isEmpty()) {
                        conversation = conversationRepo.findByIdAndUserId(request.getConversationId(), username)
                                        .orElseThrow(() -> new RuntimeException(
                                                        "Conversation not found: " + request.getConversationId()));
                } else {
                        String title = request.getQuery().length() > 50
                                        ? request.getQuery().substring(0, 50) + "..."
                                        : request.getQuery();
                        conversation = Conversation.builder()
                                        .title(title)
                                        .userId(username)
                                        .build();
                        conversation = conversationRepo.save(conversation);
                }

                ChatMessage userMessage = ChatMessage.builder()
                                .conversation(conversation)
                                .role("user")
                                .content(request.getQuery())
                                .timestamp(LocalDateTime.now())
                                .build();
                messageRepo.save(userMessage);

                log.info("[CHAT] Processing query for conversation: {} (user: {})", conversation.getId(), username);
                Map<String, Object> aiResponse = aiServiceClient.queryRag(request.getQuery());

                String answer = (String) aiResponse.getOrDefault("answer", "Unable to generate response.");
                String sources = (String) aiResponse.getOrDefault("sources", "");
                String status = (String) aiResponse.getOrDefault("status", "success");

                double confidence = aiResponse.containsKey("confidence")
                                ? ((Number) aiResponse.get("confidence")).doubleValue()
                                : 0.0;
                String confidenceLabel = (String) aiResponse.getOrDefault("confidenceLabel", "low");

                @SuppressWarnings("unchecked")
                java.util.List<Map<String, Object>> chunksPreview = aiResponse.containsKey("chunksPreview")
                                ? (java.util.List<Map<String, Object>>) aiResponse.get("chunksPreview")
                                : java.util.List.of();

                String chunksJson = "";
                try {
                        chunksJson = objectMapper.writeValueAsString(chunksPreview);
                } catch (Exception e) {
                        log.warn("[CHAT] Failed to serialize chunksPreview", e);
                }

                ChatMessage aiMessage = ChatMessage.builder()
                                .conversation(conversation)
                                .role("assistant")
                                .content(answer)
                                .sources(sources)
                                .confidence(confidence)
                                .confidenceLabel(confidenceLabel)
                                .chunksPreviewJson(chunksJson)
                                .timestamp(LocalDateTime.now())
                                .build();
                messageRepo.save(aiMessage);

                conversation.setUpdatedAt(LocalDateTime.now());
                conversationRepo.save(conversation);

                return QueryResponse.builder()
                                .answer(answer)
                                .sources(sources)
                                .conversationId(conversation.getId())
                                .messageId(aiMessage.getId())
                                .status(status)
                                .confidence(confidence)
                                .confidenceLabel(confidenceLabel)
                                .chunksPreview(chunksPreview)
                                .build();
        }

        public List<ConversationDto> getAllConversations(String username) {
                return conversationRepo.findByUserIdOrderByUpdatedAtDesc(username).stream()
                                .map(this::toDto)
                                .collect(Collectors.toList());
        }

        public ConversationDto getConversation(String id, String username) {
                Conversation conv = conversationRepo.findByIdAndUserId(id, username)
                                .orElseThrow(() -> new RuntimeException("Conversation not found: " + id));
                return toDto(conv);
        }

        @Transactional
        public void deleteConversation(String id, String username) {
                Conversation conv = conversationRepo.findByIdAndUserId(id, username)
                                .orElseThrow(() -> new RuntimeException("Conversation not found: " + id));
                conversationRepo.delete(conv);
        }

        @Transactional
        public ConversationDto createConversation(String title, String username) {
                Conversation conv = Conversation.builder()
                                .title(title != null ? title : "New Chat")
                                .userId(username)
                                .build();
                conv = conversationRepo.save(conv);
                return toDto(conv);
        }

        private ConversationDto toDto(Conversation conv) {
                List<ConversationDto.MessageDto> messageDtos = conv.getMessages().stream()
                                .map(m -> ConversationDto.MessageDto.builder()
                                                .id(m.getId())
                                                .role(m.getRole())
                                                .content(m.getContent())
                                                .sources(m.getSources())
                                                .confidence(m.getConfidence() != null ? m.getConfidence() : 0.0)
                                                .confidenceLabel(m.getConfidenceLabel() != null ? m.getConfidenceLabel()
                                                                : "")
                                                .chunksPreviewJson(m.getChunksPreviewJson())
                                                .timestamp(m.getTimestamp())
                                                .build())
                                .collect(Collectors.toList());

                return ConversationDto.builder()
                                .id(conv.getId())
                                .title(conv.getTitle())
                                .createdAt(conv.getCreatedAt())
                                .updatedAt(conv.getUpdatedAt())
                                .messages(messageDtos)
                                .build();
        }
}
