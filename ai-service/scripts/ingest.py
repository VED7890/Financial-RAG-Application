import os
import hashlib
import re
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from scripts import vectorstore

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


def extract_metadata_from_filename(filename: str) -> dict:
    """Extract company, filing type, year, and quarter from a PDF filename."""
    name = filename.lower().replace(".pdf", "").replace("_", " ").replace("-", " ")

    company = ""
    filing_type = ""
    year = None
    quarter = ""

    companies = ["amazon", "apple", "google", "alphabet", "microsoft", "meta", "tesla", "nvidia"]
    for c in companies:
        if c in name:
            company = c
            if company == "alphabet":
                company = "google"
            break

    filing_types = {
        "10 k": "10-k", "10k": "10-k",
        "10 q": "10-q", "10q": "10-q",
        "8 k": "8-k", "8k": "8-k",
        "annual": "10-k",
    }
    for pattern, ftype in filing_types.items():
        if pattern in name:
            filing_type = ftype
            break

    year_match = re.search(r'20[12]\d', name)
    if year_match:
        year = int(year_match.group())

    quarter_match = re.search(r'q([1-4])', name)
    if quarter_match:
        quarter = f"Q{quarter_match.group(1)}"

    return {
        "company": company,
        "filing_type": filing_type,
        "year": year or 0,
        "quarter": quarter,
        "source_filename": filename,
    }


def _file_hash(filepath: str) -> str:
    """Compute MD5 hash of a file for deduplication."""
    h = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def ingest_pdf(filepath: str) -> dict:
    """Ingest a single PDF: extract text, chunk it, and store in ChromaDB."""
    filename = os.path.basename(filepath)
    file_hash = _file_hash(filepath)

    # Check for duplicate via hash stored in metadata
    existing = vectorstore.vector_store.get(
        where={"file_hash": file_hash},
        limit=1,
        include=["metadatas"]
    )
    if existing and existing.get("ids"):
        print(f"  [SKIP] Already ingested: {filename}")
        return {"file": filename, "status": "skipped", "chunks": 0}

    loader = PyPDFLoader(filepath)
    pages = loader.load()

    if not pages:
        print(f"  [WARN] No pages extracted: {filename}")
        return {"file": filename, "status": "empty", "chunks": 0}

    metadata = extract_metadata_from_filename(filename)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    all_chunks = []
    for page in pages:
        chunks = splitter.split_text(page.page_content)
        for i, chunk_text in enumerate(chunks):
            chunk_meta = {
                **metadata,
                "page": page.metadata.get("page", 0) + 1,
                "chunk_index": i,
                "file_hash": file_hash,
            }
            all_chunks.append((chunk_text, chunk_meta))

    if not all_chunks:
        return {"file": filename, "status": "no_chunks", "chunks": 0}

    # Batch insert into ChromaDB
    BATCH_SIZE = 100
    for i in range(0, len(all_chunks), BATCH_SIZE):
        batch = all_chunks[i:i + BATCH_SIZE]
        texts = [c[0] for c in batch]
        metas = [c[1] for c in batch]
        ids = [f"{file_hash}_{i + j}" for j in range(len(batch))]
        vectorstore.vector_store.add_texts(texts=texts, metadatas=metas, ids=ids)

    print(f"  [OK] Ingested {filename}: {len(all_chunks)} chunks")
    return {"file": filename, "status": "ingested", "chunks": len(all_chunks)}


def ingest_all_pdfs(data_dir: str = None) -> dict:
    """Ingest all PDFs found in the data directory tree."""
    if data_dir is None:
        data_dir = os.getenv("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data"))

    data_path = Path(data_dir)
    if not data_path.exists():
        return {"error": f"Data directory not found: {data_dir}", "total_files": 0}

    pdf_files = sorted(data_path.rglob("*.pdf"))
    print(f"\n[INGEST] Found {len(pdf_files)} PDF files in {data_path}")

    results = []
    for pdf in pdf_files:
        try:
            result = ingest_pdf(str(pdf))
            results.append(result)
        except Exception as e:
            print(f"  [ERROR] Failed to ingest {pdf.name}: {e}")
            results.append({"file": pdf.name, "status": "error", "error": str(e)})

    ingested = sum(1 for r in results if r["status"] == "ingested")
    skipped = sum(1 for r in results if r["status"] == "skipped")
    total_chunks = sum(r.get("chunks", 0) for r in results)

    print(f"\n[INGEST] Complete: {ingested} ingested, {skipped} skipped, {total_chunks} total chunks")

    return {
        "total_files": len(pdf_files),
        "files_ingested": ingested,
        "files_skipped": skipped,
        "total_chunks": total_chunks,
        "details": results,
    }
