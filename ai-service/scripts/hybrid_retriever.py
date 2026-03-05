from typing import Optional
from rank_bm25 import BM25Plus
from langchain_core.documents import Document

from scripts import vectorstore

_bm25_index = None
_bm25_docs = None
_bm25_corpus = None


def _build_bm25_index():
    """Build the BM25 index from all chunks stored in ChromaDB."""
    global _bm25_index, _bm25_docs, _bm25_corpus

    print("[HYBRID] Building BM25 index from stored chunks...")
    all_data = vectorstore.get_all_chunks()

    ids = all_data.get("ids", [])
    texts = all_data.get("documents", [])
    metadatas = all_data.get("metadatas", [])

    if not texts:
        print("[HYBRID] No documents in store — BM25 index empty")
        _bm25_index = None
        _bm25_docs = []
        _bm25_corpus = []
        return

    _bm25_docs = []
    _bm25_corpus = []

    for doc_id, text, meta in zip(ids, texts, metadatas):
        doc = Document(page_content=text, metadata={**meta, "_id": doc_id})
        _bm25_docs.append(doc)
        _bm25_corpus.append(text.lower().split())

    _bm25_index = BM25Plus(_bm25_corpus)
    print(f"[HYBRID] BM25 index built with {len(_bm25_docs)} chunks")


def rebuild_bm25_index():
    """Force-rebuild the BM25 index. Called after document ingestion."""
    _build_bm25_index()


def _dense_retrieve(query: str, k: int = 12, metadata_filter: Optional[dict] = None) -> list:
    """Retrieve top-k chunks using vector similarity search via ChromaDB."""
    search_kwargs = {"k": k}
    if metadata_filter:
        search_kwargs["filter"] = metadata_filter

    results = vectorstore.vector_store.similarity_search(
        query=query,
        **search_kwargs
    )

    print(f"[DENSE] Retrieved {len(results)} chunks")
    return results


def _sparse_retrieve(query: str, k: int = 12, metadata_filter: Optional[dict] = None) -> list:
    """Retrieve top-k chunks using BM25 keyword matching."""
    global _bm25_index, _bm25_docs

    if _bm25_index is None:
        _build_bm25_index()

    if not _bm25_docs:
        return []

    query_tokens = query.lower().split()
    scores = _bm25_index.get_scores(query_tokens)

    scored_pairs = sorted(
        zip(range(len(scores)), scores),
        key=lambda x: x[1],
        reverse=True,
    )

    results = []
    for idx, score in scored_pairs:
        if score <= 0:
            continue

        doc = _bm25_docs[idx]

        if metadata_filter and not _matches_filter(doc.metadata, metadata_filter):
            continue

        results.append(doc)
        if len(results) >= k:
            break

    print(f"[BM25] Retrieved {len(results)} chunks")
    return results


def _matches_filter(metadata: dict, filter_spec: dict) -> bool:
    """Check if metadata matches a ChromaDB-style filter (supports $and, $or, $in)."""
    for key, value in filter_spec.items():
        if key == "$and":
            return all(_matches_filter(metadata, cond) for cond in value)
        if key == "$or":
            return any(_matches_filter(metadata, cond) for cond in value)
        if key == "$in":
            continue
        if isinstance(value, dict):
            if "$in" in value:
                if metadata.get(key) not in value["$in"]:
                    return False
            continue
        if metadata.get(key) != value:
            return False
    return True


def retrieve(query: str, k_per_path: int = 12, metadata_filter: Optional[dict] = None) -> list:
    """Combine dense (ChromaDB) and sparse (BM25) retrieval with deduplication."""
    dense_results = _dense_retrieve(query, k=k_per_path, metadata_filter=metadata_filter)
    sparse_results = _sparse_retrieve(query, k=k_per_path, metadata_filter=metadata_filter)

    seen = set()
    merged = []

    for doc in dense_results + sparse_results:
        key = hash(doc.page_content[:200])
        if key not in seen:
            seen.add(key)
            merged.append(doc)

    print(f"[HYBRID] Merged: {len(dense_results)} dense + {len(sparse_results)} sparse → {len(merged)} unique")
    return merged
