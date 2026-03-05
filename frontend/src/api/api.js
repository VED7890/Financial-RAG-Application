const API_BASE = '/api';

function getToken() {
    return localStorage.getItem('token');
}

function setToken(token) {
    localStorage.setItem('token', token);
}

function clearToken() {
    localStorage.removeItem('token');
}

function authHeaders() {
    const token = getToken();
    return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request(url, options = {}) {
    const response = await fetch(url, {
        ...options,
        headers: {
            'Content-Type': 'application/json',
            ...authHeaders(),
            ...options.headers,
        },
    });

    if (!response.ok) {
        const error = await response.json().catch(() => ({ error: response.statusText }));
        throw new Error(error.error || error.message || `Request failed: ${response.status}`);
    }

    if (response.status === 204) return null;
    return response.json();
}

export async function register(username, password) {
    const data = await request(`${API_BASE}/auth/register`, {
        method: 'POST',
        body: JSON.stringify({ username, password }),
    });
    setToken(data.token);
    return data;
}

export async function login(username, password) {
    const data = await request(`${API_BASE}/auth/login`, {
        method: 'POST',
        body: JSON.stringify({ username, password }),
    });
    setToken(data.token);
    return data;
}

export function logout() {
    clearToken();
}

export async function getCurrentUser() {
    const token = getToken();
    if (!token) return null;
    try {
        return await request(`${API_BASE}/auth/me`);
    } catch {
        clearToken();
        return null;
    }
}

export async function sendChatMessage(query, conversationId = null) {
    return request(`${API_BASE}/chat`, {
        method: 'POST',
        body: JSON.stringify({ query, conversationId }),
    });
}

export async function getConversations() {
    return request(`${API_BASE}/conversations`);
}

export async function getConversation(id) {
    return request(`${API_BASE}/conversations/${id}`);
}

export async function deleteConversation(id) {
    return request(`${API_BASE}/conversations/${id}`, { method: 'DELETE' });
}

export async function triggerIngestion() {
    return request(`${API_BASE}/ingest`, { method: 'POST' });
}

export async function getDocumentStats() {
    return request(`${API_BASE}/documents/stats`);
}
