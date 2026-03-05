import { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';

export default function ChatInterface({ messages, onSend, loading, user }) {
    const [input, setInput] = useState('');
    const [expandedChunks, setExpandedChunks] = useState({});
    const chatEndRef = useRef(null);

    useEffect(() => {
        chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages, loading]);

    const handleSubmit = (e) => {
        e.preventDefault();
        if (!input.trim() || loading) return;
        onSend(input.trim());
        setInput('');
    };

    const handleExampleClick = (query) => {
        onSend(query);
    };

    const toggleChunks = (index) => {
        setExpandedChunks(prev => ({ ...prev, [index]: !prev[index] }));
    };

    const getConfidenceClass = (label) => {
        if (label === 'high') return 'confidence-high';
        if (label === 'medium') return 'confidence-medium';
        return 'confidence-low';
    };

    const parseChunksPreview = (msg) => {
        if (msg.chunksPreview && Array.isArray(msg.chunksPreview)) return msg.chunksPreview;
        if (msg.chunksPreviewJson) {
            try { return JSON.parse(msg.chunksPreviewJson); } catch { return []; }
        }
        return [];
    };

    const exampleQueries = [
        "What was Amazon's total revenue in 2024?",
        "Compare Apple and Google's net income",
        "What are the risk factors mentioned in Tesla's 10-K?",
        "How did Amazon's AWS segment perform?",
    ];

    return (
        <div className="main-content">
            <div className="main-header">
                <h2>💬 Chat</h2>
                <span className="header-badge">RAG Pipeline v2.0</span>
            </div>

            <div className="chat-area">
                {messages.length === 0 && !loading ? (
                    <div className="welcome-screen">
                        <div className="welcome-icon">📊</div>
                        <h2>Financial RAG Assistant</h2>
                        <p>Ask questions about SEC filings. I'll find relevant information and cite my sources.</p>
                        <div className="example-queries">
                            {exampleQueries.map((q, i) => (
                                <button key={i} className="example-query" onClick={() => handleExampleClick(q)}>
                                    <span>{q}</span>
                                </button>
                            ))}
                        </div>
                    </div>
                ) : (
                    <>
                        {messages.map((msg, i) => (
                            <div key={i} className={`message message-${msg.role}`}>
                                {msg.role === 'assistant' && (
                                    <div className="message-avatar">🤖</div>
                                )}
                                <div className="message-content">
                                    {msg.role === 'assistant' ? (
                                        <>
                                            <ReactMarkdown>{msg.content}</ReactMarkdown>

                                            {msg.confidenceLabel && (
                                                <div className={`confidence-badge ${getConfidenceClass(msg.confidenceLabel)}`}>
                                                    Confidence: {msg.confidenceLabel}
                                                    {msg.confidence > 0 && ` (${(msg.confidence * 100).toFixed(0)}%)`}
                                                </div>
                                            )}

                                            {(() => {
                                                const chunks = parseChunksPreview(msg);
                                                if (chunks.length === 0) return null;
                                                return (
                                                    <div className="chunks-section">
                                                        <button
                                                            className="chunks-toggle"
                                                            onClick={() => toggleChunks(i)}
                                                        >
                                                            {expandedChunks[i] ? '▼' : '▶'} Retrieved Chunks ({chunks.length})
                                                        </button>
                                                        {expandedChunks[i] && (
                                                            <div className="chunks-list">
                                                                {chunks.map((chunk, ci) => (
                                                                    <div key={ci} className="chunk-item">
                                                                        <div className="chunk-header">
                                                                            <span className="chunk-rank">#{chunk.rank}</span>
                                                                            <span className="chunk-source">{chunk.source}</span>
                                                                            <span className="chunk-page">Page {chunk.page}</span>
                                                                            <span className="chunk-score">
                                                                                {(chunk.relevance_score * 100).toFixed(0)}%
                                                                            </span>
                                                                        </div>
                                                                        <div className="chunk-snippet">{chunk.snippet}</div>
                                                                    </div>
                                                                ))}
                                                            </div>
                                                        )}
                                                    </div>
                                                );
                                            })()}
                                        </>
                                    ) : (
                                        msg.content
                                    )}
                                </div>
                            </div>
                        ))}

                        {loading && (
                            <div className="message message-assistant">
                                <div className="message-avatar">🤖</div>
                                <div className="message-content">
                                    <div className="typing-indicator">
                                        <span></span><span></span><span></span>
                                    </div>
                                </div>
                            </div>
                        )}
                    </>
                )}
                <div ref={chatEndRef} />
            </div>

            <div className="input-area">
                <form onSubmit={handleSubmit} className="input-form">
                    <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="Ask about SEC filings..."
                        disabled={loading}
                        autoFocus
                    />
                    <button type="submit" disabled={loading || !input.trim()}>
                        {loading ? '⏳' : '➤'}
                    </button>
                </form>
            </div>
        </div>
    );
}
