package com.financialrag.controller;

import com.financialrag.model.dto.ConversationDto;
import com.financialrag.model.dto.QueryRequest;
import com.financialrag.model.dto.QueryResponse;
import com.financialrag.service.ChatService;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api")
public class ChatController {

    private final ChatService chatService;

    public ChatController(ChatService chatService) {
        this.chatService = chatService;
    }

    private String getUsername() {
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        return auth != null ? auth.getName() : "anonymous";
    }

    @PostMapping("/chat")
    public ResponseEntity<QueryResponse> chat(@Valid @RequestBody QueryRequest request) {
        QueryResponse response = chatService.processQuery(request, getUsername());
        return ResponseEntity.ok(response);
    }

    @GetMapping("/conversations")
    public ResponseEntity<List<ConversationDto>> getConversations() {
        return ResponseEntity.ok(chatService.getAllConversations(getUsername()));
    }

    @GetMapping("/conversations/{id}")
    public ResponseEntity<ConversationDto> getConversation(@PathVariable String id) {
        return ResponseEntity.ok(chatService.getConversation(id, getUsername()));
    }

    @PostMapping("/conversations")
    public ResponseEntity<ConversationDto> createConversation(@RequestBody(required = false) Map<String, String> body) {
        String title = body != null ? body.getOrDefault("title", "New Chat") : "New Chat";
        return ResponseEntity.ok(chatService.createConversation(title, getUsername()));
    }

    @DeleteMapping("/conversations/{id}")
    public ResponseEntity<Void> deleteConversation(@PathVariable String id) {
        chatService.deleteConversation(id, getUsername());
        return ResponseEntity.noContent().build();
    }
}
