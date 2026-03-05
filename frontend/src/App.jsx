import { useState, useEffect, useCallback } from 'react';
import * as api from './api/api';
import ChatInterface from './components/ChatInterface';
import ConversationSidebar from './components/ConversationSidebar';
import IngestionModal from './components/IngestionModal';
import LoginPage from './components/LoginPage';

export default function App() {
    const [user, setUser] = useState(null);
    const [conversations, setConversations] = useState([]);
    const [activeConversationId, setActiveConversationId] = useState(null);
    const [messages, setMessages] = useState([]);
    const [loading, setLoading] = useState(false);
    const [docStats, setDocStats] = useState(null);
    const [showIngestion, setShowIngestion] = useState(false);
    const [appLoading, setAppLoading] = useState(true);

    useEffect(() => {
        const checkAuth = async () => {
            try {
                const userData = await api.getCurrentUser();
                if (userData) setUser(userData);
            } catch {
                // Not authenticated
            } finally {
                setAppLoading(false);
            }
        };
        checkAuth();
    }, []);

    const loadConversations = useCallback(async () => {
        try {
            const convs = await api.getConversations();
            setConversations(convs);
        } catch (err) {
            console.error('Failed to load conversations:', err);
        }
    }, []);

    const loadDocStats = useCallback(async () => {
        try {
            const stats = await api.getDocumentStats();
            setDocStats(stats);
        } catch {
            // Stats not available
        }
    }, []);

    useEffect(() => {
        if (user) {
            loadConversations();
            loadDocStats();
        }
    }, [user, loadConversations, loadDocStats]);

    const handleLogin = (userData) => {
        setUser(userData);
    };

    const handleLogout = () => {
        api.logout();
        setUser(null);
        setConversations([]);
        setMessages([]);
        setActiveConversationId(null);
        setDocStats(null);
    };

    const handleNewChat = () => {
        setActiveConversationId(null);
        setMessages([]);
    };

    const handleSelectConversation = async (convId) => {
        setActiveConversationId(convId);
        try {
            const conv = await api.getConversation(convId);
            setMessages(conv.messages || []);
        } catch (err) {
            console.error('Failed to load conversation:', err);
        }
    };

    const handleDeleteConversation = async (convId) => {
        try {
            await api.deleteConversation(convId);
            setConversations(prev => prev.filter(c => c.id !== convId));
            if (activeConversationId === convId) {
                setActiveConversationId(null);
                setMessages([]);
            }
        } catch (err) {
            console.error('Failed to delete conversation:', err);
        }
    };

    const handleSendMessage = async (query) => {
        const userMessage = { role: 'user', content: query, timestamp: new Date().toISOString() };
        setMessages(prev => [...prev, userMessage]);
        setLoading(true);

        try {
            const response = await api.sendChatMessage(query, activeConversationId);

            const aiMessage = {
                role: 'assistant',
                content: response.answer,
                sources: response.sources,
                confidence: response.confidence,
                confidenceLabel: response.confidenceLabel,
                chunksPreview: response.chunksPreview,
                chunksPreviewJson: response.chunksPreview ? JSON.stringify(response.chunksPreview) : null,
                timestamp: new Date().toISOString(),
            };

            setMessages(prev => [...prev, aiMessage]);

            if (!activeConversationId && response.conversationId) {
                setActiveConversationId(response.conversationId);
            }

            loadConversations();
        } catch (err) {
            const errorMessage = {
                role: 'assistant',
                content: `Error: ${err.message}. Please try again.`,
                timestamp: new Date().toISOString(),
            };
            setMessages(prev => [...prev, errorMessage]);
        } finally {
            setLoading(false);
        }
    };

    if (appLoading) {
        return (
            <div className="app-loading">
                <div className="loading-spinner" />
                <p>Loading...</p>
            </div>
        );
    }

    if (!user) {
        return <LoginPage onLogin={handleLogin} />;
    }

    return (
        <div className="app-container">
            <ConversationSidebar
                conversations={conversations}
                activeId={activeConversationId}
                onSelect={handleSelectConversation}
                onDelete={handleDeleteConversation}
                onNewChat={handleNewChat}
                docStats={docStats}
                user={user}
                onLogout={handleLogout}
                onIngest={() => setShowIngestion(true)}
            />
            <ChatInterface
                messages={messages}
                onSend={handleSendMessage}
                loading={loading}
                user={user}
            />
            {showIngestion && (
                <IngestionModal
                    onClose={() => {
                        setShowIngestion(false);
                        loadDocStats();
                    }}
                />
            )}
        </div>
    );
}
