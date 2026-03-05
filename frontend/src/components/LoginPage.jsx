import { useState } from 'react';
import * as api from '../api/api';

export default function LoginPage({ onLogin }) {
    const [isRegister, setIsRegister] = useState(false);
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        setLoading(true);

        try {
            let data;
            if (isRegister) {
                data = await api.register(username, password);
            } else {
                data = await api.login(username, password);
            }
            onLogin(data);
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="login-container">
            <div className="login-card">
                <div className="login-header">
                    <div className="login-icon">📊</div>
                    <h1>Financial RAG</h1>
                    <p>AI-Powered SEC Filing Analysis</p>
                </div>

                <form onSubmit={handleSubmit} className="login-form">
                    <h2>{isRegister ? '✨ Create Account' : '👋 Welcome Back'}</h2>

                    {error && <div className="login-error">⚠️ {error}</div>}

                    <div className="form-group">
                        <label>Username</label>
                        <input
                            type="text"
                            value={username}
                            onChange={e => setUsername(e.target.value)}
                            placeholder="Enter your username"
                            required
                            minLength={3}
                            autoFocus
                        />
                    </div>

                    <div className="form-group">
                        <label>Password</label>
                        <input
                            type="password"
                            value={password}
                            onChange={e => setPassword(e.target.value)}
                            placeholder="Enter your password"
                            required
                            minLength={6}
                        />
                    </div>

                    <button type="submit" className="login-btn" disabled={loading}>
                        {loading ? '⏳ Please wait...' : isRegister ? '🚀 Create Account' : '🔐 Sign In'}
                    </button>

                    <div className="login-toggle">
                        {isRegister ? 'Already have an account?' : "Don't have an account?"}{' '}
                        <button
                            type="button"
                            className="toggle-link"
                            onClick={() => { setIsRegister(!isRegister); setError(''); }}
                        >
                            {isRegister ? 'Sign In' : 'Register'}
                        </button>
                    </div>

                    {isRegister && (
                        <div className="login-note">
                            ✨ First user gets <strong>Admin</strong> role — can ingest documents & manage system
                        </div>
                    )}
                </form>
            </div>
        </div>
    );
}
