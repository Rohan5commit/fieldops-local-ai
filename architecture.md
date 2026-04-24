# Architecture

## System overview

FieldOps Local AI is a local-first RAG application built around **Actian VectorAI DB**.

```text
User upload / seed data
        |
        v
Extraction (PDF text, OCR, Markdown, notes, images)
        |
        v
Chunking + metadata enrichment
        |
        v
Local embeddings (Sentence Transformers or deterministic hash fallback)
        |
        v
Actian VectorAI DB
        |
        +--> semantic retrieval
        +--> metadata-filtered incident lookup
        +--> source chunk recall for citations
        |
        v
Grounded answer / triage layer
        |
        +--> optional NVIDIA NIM synthesis
        +--> local extractive fallback
        |
        v
FastAPI web UI
```

## Components

| Layer | Implementation | Purpose |
|---|---|---|
| Web UI | FastAPI + Jinja + vanilla JS | Upload, search, ask, triage, citations |
| Extraction | `pypdf`, `pytesseract`, `Pillow`, `pdftoppm` | Parse PDFs, notes, Markdown, and images |
| Chunking | `app/core/chunking.py` | Turn long docs into retrievable evidence units |
| Embeddings | Sentence Transformers with deterministic hash fallback | Local semantic vectors without hard cloud dependency |
| Vector store | Actian VectorAI DB via `cortex` Python client | Primary retrieval/index layer |
| Grounded synthesis | Optional NVIDIA NIM + local fallback | Grounded answers over retrieved evidence |
| Catalog | JSON metadata manifest | UI document list and source viewer support |

## Ingestion pipeline

1. File enters via upload page or demo seed script.
2. Extraction layer reads text directly or applies OCR when needed.
3. The document is chunked with overlap so steps and procedures remain intact.
4. Each chunk is embedded locally.
5. The vector plus metadata payload is upserted into **Actian VectorAI DB** and flushed so snapshots persist across restarts.
6. A lightweight local catalog stores document-level metadata for the UI.
7. On startup, the app reconciles the local catalog against VectorAI DB and reindexes if the vector store is empty.

## Retrieval pipeline

1. Query is embedded locally.
2. VectorAI DB performs semantic nearest-neighbor search.
3. VectorAI payload filters narrow by source type, equipment, date, or tag.
4. App applies a keyword rerank for practical hybrid search.
5. Top chunks become citations, similar cases, and grounded evidence.

## Grounded answer flow

1. Retrieve top evidence chunks from VectorAI DB.
2. If NVIDIA NIM is configured, send only the evidence + question for synthesis.
3. If no LLM is configured, produce an extractive answer and action checklist from the retrieved chunks.
4. Return answer with explicit uncertainty and citations.

## Offline / edge path

- Core search works with local embeddings and local VectorAI DB.
- A guaranteed no-network path is available by setting `FIELDOPS_EMBEDDING_BACKEND=hash`.
- NVIDIA NIM is optional, not required.
- The VectorAI DB Docker image is Linux/amd64; the Python client remains portable for developer setups.
