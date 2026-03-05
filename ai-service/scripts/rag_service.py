import os
from openai import OpenAI

from scripts import vectorstore, hybrid_retriever, reranker
from scripts.query_analyzer import analyze

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

STRICT_SYSTEM_PROMPT = """You are a financial analysis assistant. Answer questions ONLY using the provided context from SEC filings.

RULES:
1. Use ONLY information from the provided context — never make up numbers or facts
2. If the context doesn't contain enough information, say so clearly
3. Cite sources with [Source: filename, Page X] format
4. Format responses with clear headings, bullet points, and tables when appropriate
5. For financial figures, include the exact numbers from the source documents
6. If comparing companies, organize the comparison in a structured format"""

COMPARISON_SYSTEM_PROMPT = """You are a financial analysis assistant specializing in company comparisons. Compare companies ONLY using the provided context from SEC filings.

RULES:
1. Use ONLY information from the provided context — never make up numbers
2. Structure comparisons using tables or side-by-side format
3. Cite sources with [Source: filename, Page X]
4. Highlight key differences and similarities
5. If data is missing for a company, explicitly state that"""


def query(user_query: str) -> dict:
    """Main entry point for the RAG pipeline."""
    analyzed = analyze(user_query)

    if analyzed.is_comparison and len(analyzed.companies) >= 2:
        return _query_comparison(user_query, analyzed)
    else:
        return _query_single(user_query, analyzed)


def _query_single(user_query: str, analyzed) -> dict:
    """Execute the RAG pipeline for a single-company or general query."""
    metadata_filter = analyzed.get_single_filter()
    print(f"[RAG] Single query with filter: {metadata_filter}")

    candidates = hybrid_retriever.retrieve(
        query=user_query,
        k_per_path=12,
        metadata_filter=metadata_filter,
    )

    if not candidates:
        return {
            "answer": "I couldn't find relevant documents for your query. Please try rephrasing or check available documents.",
            "sources": [],
            "chunks_used": 0,
            "confidence": 0.0,
            "confidence_label": "low",
            "chunks_preview": [],
        }

    reranked, confidence, confidence_label = reranker.rerank(
        query=user_query,
        candidates=candidates,
        top_k=5,
    )

    context = _format_context(reranked)
    sources = _extract_sources(reranked)
    chunks_preview = _build_chunks_preview(reranked)

    answer = _call_llm(user_query, context, STRICT_SYSTEM_PROMPT)

    return {
        "answer": answer,
        "sources": sources,
        "chunks_used": len(reranked),
        "confidence": confidence,
        "confidence_label": confidence_label,
        "chunks_preview": chunks_preview,
    }


def _query_comparison(user_query: str, analyzed) -> dict:
    """Execute the RAG pipeline for a multi-company comparison query."""
    all_reranked = []
    company_filters = analyzed.get_company_filters()

    for i, company in enumerate(analyzed.companies):
        meta_filter = company_filters[i] if i < len(company_filters) else None
        print(f"[RAG] Comparison — retrieving for {company} with filter: {meta_filter}")

        candidates = hybrid_retriever.retrieve(
            query=user_query,
            k_per_path=10,
            metadata_filter=meta_filter,
        )

        if candidates:
            reranked, _, _ = reranker.rerank(
                query=user_query,
                candidates=candidates,
                top_k=4,
            )
            all_reranked.extend(reranked)

    if not all_reranked:
        return {
            "answer": "I couldn't find relevant documents for the comparison. Please check available documents.",
            "sources": [],
            "chunks_used": 0,
            "confidence": 0.0,
            "confidence_label": "low",
            "chunks_preview": [],
        }

    context = _format_context(all_reranked)
    sources = _extract_sources(all_reranked)
    chunks_preview = _build_chunks_preview(all_reranked)

    answer = _call_llm(user_query, context, COMPARISON_SYSTEM_PROMPT)

    avg_confidence = sum(
        doc.metadata.get("rerank_score", 0) for doc in all_reranked
    ) / len(all_reranked)
    confidence_label = "high" if avg_confidence > 0.7 else "medium" if avg_confidence > 0.4 else "low"

    return {
        "answer": answer,
        "sources": sources,
        "chunks_used": len(all_reranked),
        "confidence": round(avg_confidence, 3),
        "confidence_label": confidence_label,
        "chunks_preview": chunks_preview,
    }


def _format_context(docs: list) -> str:
    """Format reranked documents into a context string for the LLM."""
    parts = []
    for i, doc in enumerate(docs, 1):
        meta = doc.metadata
        header = f"[Chunk {i}] Source: {meta.get('source_filename', 'unknown')}, Page {meta.get('page', '?')}"
        if meta.get("company"):
            header += f", Company: {meta['company']}"
        parts.append(f"{header}\n{doc.page_content}")
    return "\n\n---\n\n".join(parts)


def _extract_sources(docs: list) -> list:
    """Extract unique source citations from documents."""
    seen = set()
    sources = []
    for doc in docs:
        meta = doc.metadata
        key = (meta.get("source_filename", ""), meta.get("page", 0))
        if key not in seen:
            seen.add(key)
            sources.append({
                "file": meta.get("source_filename", ""),
                "page": meta.get("page", 0),
                "company": meta.get("company", ""),
                "filing_type": meta.get("filing_type", ""),
                "year": meta.get("year"),
            })
    return sources


def _build_chunks_preview(docs: list) -> list:
    """Build chunk preview data for the frontend transparency section."""
    previews = []
    for i, doc in enumerate(docs, 1):
        meta = doc.metadata
        previews.append({
            "rank": i,
            "source": meta.get("source_filename", "unknown"),
            "page": meta.get("page", 0),
            "company": meta.get("company", ""),
            "relevance_score": round(meta.get("rerank_score", 0), 4),
            "snippet": doc.page_content[:300] + "..." if len(doc.page_content) > 300 else doc.page_content,
        })
    return previews


def _call_llm(query: str, context: str, system_prompt: str) -> str:
    """Call the OpenAI API with context and query."""
    user_message = f"""Context from SEC filings:

{context}

---

Question: {query}

Provide a detailed, well-structured answer based ONLY on the context above."""

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        temperature=0.1,
        max_tokens=2000,
    )

    return response.choices[0].message.content
