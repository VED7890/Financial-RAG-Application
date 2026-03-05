export default function ConversationSidebar({
    conversations, activeId, onSelect, onDelete, onNewChat,
    docStats, user, onLogout, onIngest,
}) {
    return (
        <div className="sidebar">
            <div className="sidebar-header">
                <div className="sidebar-logo">
                    <div className="logo-icon">📊</div>
                    <div>
                        <h1>Financial RAG</h1>
                        <div className="subtitle">SEC Filing Intelligence</div>
                    </div>
                </div>
                <button className="new-chat-btn" onClick={onNewChat}>
                    <span>+ New Chat</span>
                </button>
            </div>

            <div className="conversation-list">
                {conversations.map(conv => (
                    <div
                        key={conv.id}
                        className={`conversation-item ${conv.id === activeId ? 'active' : ''}`}
                        onClick={() => onSelect(conv.id)}
                    >
                        <span className="conv-title">{conv.title}</span>
                        <button
                            className="conv-delete"
                            onClick={(e) => { e.stopPropagation(); onDelete(conv.id); }}
                            title="Delete conversation"
                        >
                            ✕
                        </button>
                    </div>
                ))}
                {conversations.length === 0 && (
                    <div style={{ padding: '20px', textAlign: 'center', color: 'var(--text-muted)', fontSize: '13px' }}>
                        No conversations yet
                    </div>
                )}
            </div>

            <div className="sidebar-footer">
                {user?.role === 'ADMIN' && (
                    <button className="ingest-btn" onClick={onIngest}>
                        📥 Ingest Documents
                    </button>
                )}

                {docStats && !docStats.error && (
                    <div className="doc-stats">
                        <div className="stat-row">
                            <span>Documents</span>
                            <span className="stat-value">{docStats.total_files || 0}</span>
                        </div>
                        <div className="stat-row">
                            <span>Chunks</span>
                            <span className="stat-value">{docStats.total_chunks || 0}</span>
                        </div>
                    </div>
                )}

                <div className="user-section">
                    <div className="user-info">
                        <div className="user-avatar">👤</div>
                        <div>
                            <div className="user-name">{user?.username}</div>
                            <div className="user-role">{user?.role}</div>
                        </div>
                    </div>
                    <button className="logout-btn" onClick={onLogout} title="Logout">🚪</button>
                </div>
            </div>
        </div>
    );
}
