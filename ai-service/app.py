from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional
import traceback

from scripts.ingest import ingest_all_pdfs
from scripts import vectorstore, hybrid_retriever, rag_service

app = FastAPI(
    title="Financial RAG AI Service",
    description="Production-grade RAG pipeline for SEC filing analysis",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    """Request body for user queries."""
    query: str = Field(..., description="The user's financial query")


class SourceInfo(BaseModel):
    """Citation information for a single source used in the answer."""
    file: str
    page: int
    company: str = ""
    filing_type: str = ""
    year: Optional[int] = None


class QueryResponse(BaseModel):
    """Response containing the RAG pipeline result."""
    answer: str
    sources: list[SourceInfo] = []
    chunks_used: int = 0
    status: str = "success"
    confidence: float = 0.0
    confidence_label: str = "low"
    chunks_preview: list[dict] = []


class IngestionRequest(BaseModel):
    """Optional request body for the ingestion endpoint."""
    data_dir: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    service: str = "ai-service"
    version: str = "2.0.0"


@app.get("/ai/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="healthy")


@app.post("/ai/query", response_model=QueryResponse)
async def query_rag(request: QueryRequest):
    """Run the RAG pipeline on a user query."""
    try:
        result = rag_service.query(request.query)

        sources = [
            SourceInfo(
                file=s.get("file", ""),
                page=s.get("page", 0),
                company=s.get("company", ""),
                filing_type=s.get("filing_type", ""),
                year=s.get("year"),
            )
            for s in result.get("sources", [])
        ]

        return QueryResponse(
            answer=result["answer"],
            sources=sources,
            chunks_used=result.get("chunks_used", 0),
            status="success",
            confidence=result.get("confidence", 0.0),
            confidence_label=result.get("confidence_label", "low"),
            chunks_preview=result.get("chunks_preview", []),
        )

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"RAG pipeline error: {str(e)}")


@app.post("/ai/ingest")
async def ingest_documents(request: IngestionRequest = IngestionRequest()):
    """Ingest all PDFs from the data directory into ChromaDB."""
    try:
        print(f"\n{'='*60}")
        print(f"[INGEST] Starting document ingestion...")
        print(f"{'='*60}")

        result = ingest_all_pdfs(request.data_dir)
        hybrid_retriever.rebuild_bm25_index()

        return result

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Ingestion error: {str(e)}")


@app.get("/ai/documents/stats")
async def document_stats():
    """Get statistics about all ingested documents."""
    try:
        return vectorstore.get_stats()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/ai/documents")
async def list_documents():
    """List all ingested documents grouped by source file."""
    try:
        all_docs = vectorstore.vector_store.get(include=["metadatas"])
        files = {}

        for meta in all_docs.get("metadatas", []):
            source = meta.get("source_filename", "unknown")
            if source not in files:
                files[source] = {
                    "source": source,
                    "company": meta.get("company", ""),
                    "filing_type": meta.get("filing_type", ""),
                    "year": meta.get("year", ""),
                    "quarter": meta.get("quarter", ""),
                    "chunks": 0,
                }
            files[source]["chunks"] += 1

        return {"documents": list(files.values())}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
