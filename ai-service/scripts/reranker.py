import os
from sentence_transformers import CrossEncoder

MODEL_NAME = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
print(f"[RERANKER] Loading model: {MODEL_NAME}")
cross_encoder = CrossEncoder(MODEL_NAME)


def rerank(query: str, candidates: list, top_k: int = 5) -> tuple:
    """Re-rank candidates using a cross-encoder model.

    Returns:
        tuple: (top_k documents, confidence score, confidence label)
    """
    if not candidates:
        return [], 0.0, "low"

    pairs = [(query, doc.page_content) for doc in candidates]
    scores = cross_encoder.predict(pairs)

    scored_docs = sorted(
        zip(candidates, scores),
        key=lambda x: x[1],
        reverse=True,
    )

    top_docs = []
    for doc, score in scored_docs[:top_k]:
        normalized_score = max(0.0, min(1.0, (score + 5) / 15))
        doc.metadata["rerank_score"] = round(normalized_score, 4)
        top_docs.append(doc)

    if top_docs:
        avg_score = sum(doc.metadata["rerank_score"] for doc in top_docs) / len(top_docs)
    else:
        avg_score = 0.0

    confidence = round(avg_score, 3)
    if confidence >= 0.7:
        confidence_label = "high"
    elif confidence >= 0.4:
        confidence_label = "medium"
    else:
        confidence_label = "low"

    print(f"[RERANKER] Top {len(top_docs)} selected, confidence: {confidence} ({confidence_label})")
    return top_docs, confidence, confidence_label
