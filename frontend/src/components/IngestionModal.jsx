import { useState } from 'react';
import * as api from '../api/api';

export default function IngestionModal({ onClose }) {
    const [status, setStatus] = useState('idle');
    const [result, setResult] = useState(null);
    const [error, setError] = useState('');

    const handleIngest = async () => {
        setStatus('running');
        setError('');
        try {
            const data = await api.triggerIngestion();
            setResult(data);
            setStatus('done');
        } catch (err) {
            setError(err.message);
            setStatus('error');
        }
    };

    return (
        <div className="modal-overlay" onClick={onClose}>
            <div className="modal-content" onClick={e => e.stopPropagation()}>
                <div className="modal-header">
                    <h2>📥 Document Ingestion</h2>
                    <button className="modal-close" onClick={onClose}>✕</button>
                </div>

                <div className="modal-body">
                    {status === 'idle' && (
                        <>
                            <p>Process all PDF documents in the data directory into the vector store.</p>
                            <button className="ingest-action-btn" onClick={handleIngest}>
                                🚀 Start Ingestion
                            </button>
                        </>
                    )}

                    {status === 'running' && (
                        <div className="ingest-progress">
                            <div className="typing-indicator">
                                <span></span><span></span><span></span>
                            </div>
                            <p>Processing documents... This may take a few minutes.</p>
                        </div>
                    )}

                    {status === 'done' && result && (
                        <div className="ingest-result">
                            <h3>✅ Ingestion Complete</h3>
                            <div className="result-stats">
                                <div className="stat-row">
                                    <span>Total Files</span>
                                    <span className="stat-value">{result.total_files}</span>
                                </div>
                                <div className="stat-row">
                                    <span>Ingested</span>
                                    <span className="stat-value">{result.files_ingested}</span>
                                </div>
                                <div className="stat-row">
                                    <span>Skipped</span>
                                    <span className="stat-value">{result.files_skipped}</span>
                                </div>
                                <div className="stat-row">
                                    <span>Total Chunks</span>
                                    <span className="stat-value">{result.total_chunks}</span>
                                </div>
                            </div>
                            <button className="ingest-action-btn" onClick={onClose}>Done</button>
                        </div>
                    )}

                    {status === 'error' && (
                        <div className="ingest-error">
                            <h3>❌ Error</h3>
                            <p>{error}</p>
                            <button className="ingest-action-btn" onClick={() => setStatus('idle')}>
                                Try Again
                            </button>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
