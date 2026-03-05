# Financial RAG Application

A full-stack Retrieval-Augmented Generation (RAG) system for analyzing SEC filings (10-K, 10-Q, 8-K). Upload financial documents, ask natural language questions, and get AI-powered answers with source citations.

## Architecture

```
[React Frontend :5173] → [Spring Boot Backend :8080] → [FastAPI AI Service :8000]
                                    ↕                            ↕
                               MySQL DB                      ChromaDB
```

| Component | Stack |
|-----------|-------|
| **Frontend** | React, Vite |
| **Backend** | Spring Boot 3, Spring Security, JPA, MySQL |
| **AI Service** | FastAPI, LangChain, ChromaDB, OpenAI |

## Features

- **Hybrid Retrieval** — Dense (vector similarity via ChromaDB) + Sparse (BM25 keyword matching) for optimal document retrieval
- **Cross-Encoder Reranking** — Re-ranks retrieved chunks using a transformer model for higher precision
- **Query Analysis** — Automatically extracts companies, years, filing types, and comparison intent from natural language queries
- **Multi-Company Comparison** — Ask comparison questions and get structured side-by-side analysis
- **Confidence Scoring** — Each answer includes a confidence score and label (high/medium/low)
- **Source Citations** — Every answer cites the exact source file and page number
- **JWT Authentication** — Secure user registration and login with role-based access control
- **Admin Document Ingestion** — Admin users can ingest PDF documents through the UI

## Prerequisites

- **Python 3.10+**
- **Java 17+** (with Maven)
- **Node.js 18+**
- **MySQL 8.0+**
- **OpenAI API Key**

## Setup

### 1. Database

Create a MySQL database:

```sql
CREATE DATABASE financial_rag_db;
```

### 2. AI Service

```bash
cd ai-service
python -m venv .venv
.venv/Scripts/activate     # Windows
# source .venv/bin/activate  # macOS/Linux

pip install -r requirements.txt

cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

python app.py
```

The AI service runs on `http://localhost:8000`. API docs available at `/docs`.

### 3. Backend

```bash
cd backend
mvn spring-boot:run
```

The backend runs on `http://localhost:8080`. Update `src/main/resources/application.properties` if your MySQL credentials differ.

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend runs on `http://localhost:5173`.

### 5. Document Ingestion

1. Place PDF files in the `data/` directory (organized by company subfolder)
2. Register an account (the first user automatically gets Admin role)
3. Click **📥 Ingest Documents** in the sidebar

## Project Structure

```
├── ai-service/            # Python FastAPI — RAG pipeline
│   ├── app.py             # API endpoints
│   ├── scripts/
│   │   ├── ingest.py      # PDF ingestion pipeline
│   │   ├── vectorstore.py # ChromaDB vector store
│   │   ├── hybrid_retriever.py  # Dense + BM25 retrieval
│   │   ├── query_analyzer.py    # Query metadata extraction
│   │   ├── reranker.py    # Cross-encoder reranking
│   │   └── rag_service.py # Pipeline orchestrator
│   └── requirements.txt
├── backend/               # Java Spring Boot — API & auth
│   └── src/main/java/com/financialrag/
│       ├── controller/    # REST controllers
│       ├── model/         # Entities & DTOs
│       ├── repository/    # JPA repositories
│       ├── security/      # JWT auth & Spring Security
│       └── service/       # Business logic & AI client
├── frontend/              # React — user interface
│   └── src/
│       ├── App.jsx
│       ├── api/api.js     # API client
│       └── components/    # UI components
└── data/                  # PDF documents for ingestion
```

## API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register new user |
| POST | `/api/auth/login` | Login |
| GET | `/api/auth/me` | Get current user |

### Chat
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chat` | Send a query |
| GET | `/api/conversations` | List conversations |
| GET | `/api/conversations/:id` | Get conversation |
| DELETE | `/api/conversations/:id` | Delete conversation |

### Documents (Admin)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/ingest` | Trigger ingestion |
| GET | `/api/documents/stats` | Document statistics |
| GET | `/api/documents` | List documents |

## Tech Stack

**AI/ML:** OpenAI GPT-4o-mini, HuggingFace Embeddings (all-MiniLM-L6-v2), Cross-Encoder (ms-marco-MiniLM), BM25Plus, ChromaDB, LangChain

**Backend:** Spring Boot 3, Spring Security, Spring Data JPA, JWT (jjwt), BCrypt, MySQL

**Frontend:** React 18, Vite, React Markdown
