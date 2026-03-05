import os
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
CHROMA_DIR = os.getenv("CHROMA_PERSIST_DIR", os.path.join(os.path.dirname(__file__), "..", "chroma_financial_db"))
COLLECTION_NAME = os.getenv("CHROMA_COLLECTION", "financial_docs")

print(f"[VECTORSTORE] Embedding model: {EMBEDDING_MODEL}")
print(f"[VECTORSTORE] ChromaDB path: {CHROMA_DIR}")

embedding_model = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

vector_store = Chroma(
    collection_name=COLLECTION_NAME,
    embedding_function=embedding_model,
    persist_directory=CHROMA_DIR,
)

print(f"[VECTORSTORE] Initialized with {vector_store._collection.count()} chunks")


def get_all_chunks() -> dict:
    """Retrieve all chunks from ChromaDB (used for BM25 index building)."""
    collection = vector_store._collection
    count = collection.count()

    if count == 0:
        return {"ids": [], "documents": [], "metadatas": []}

    return collection.get(include=["documents", "metadatas"])


def get_stats() -> dict:
    """Get document statistics grouped by company and filing type."""
    all_data = get_all_chunks()
    metadatas = all_data.get("metadatas", [])

    by_company = {}
    by_filing = {}
    files = set()

    for meta in metadatas:
        company = meta.get("company", "unknown")
        filing = meta.get("filing_type", "unknown")
        source = meta.get("source_filename", "")

        by_company[company] = by_company.get(company, 0) + 1
        by_filing[filing] = by_filing.get(filing, 0) + 1
        files.add(source)

    return {
        "total_chunks": len(metadatas),
        "total_files": len(files),
        "by_company": by_company,
        "by_filing_type": by_filing,
    }


def clear_collection():
    """Delete all documents from the ChromaDB collection."""
    collection = vector_store._collection
    all_ids = collection.get()["ids"]
    if all_ids:
        collection.delete(ids=all_ids)
    print(f"[VECTORSTORE] Cleared collection: {COLLECTION_NAME}")
