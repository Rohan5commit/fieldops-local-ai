# Submission description

## Project name
FieldOps Local AI

## One-line summary
A local-first multimodal operations copilot that ingests manuals, SOPs, incident notes, and field images into **Actian VectorAI DB** for semantic search, grounded Q&A, similar-incident retrieval, and step-by-step triage guidance.

## What problem it solves
In manufacturing and field operations, critical knowledge is usually trapped in PDF manuals, SOP binders, shift notes, maintenance logs, and alarm screenshots. When a technician faces a live fault, they lose valuable time searching fragmented documents or relying on tribal knowledge.

FieldOps Local AI solves this by turning operational knowledge into a retrieval-first assistant built around **Actian VectorAI DB**. Instead of generating generic answers, the system retrieves the most relevant chunks from prior incidents and operating procedures, surfaces exact evidence, and only then generates grounded guidance.

## Why Actian VectorAI DB is central
Actian VectorAI DB is the core retrieval and indexing engine for the application.

- Every extracted document chunk is embedded and stored in VectorAI DB.
- Every operator query is embedded and searched against VectorAI DB.
- Filters like equipment, source type, tags, and dates are applied over VectorAI metadata payloads.
- Grounded answers and incident triage are built only from evidence retrieved from VectorAI DB.
- Similar-case exploration is driven by VectorAI similarity search over historical incidents.

This means the product’s most important user-facing value — finding the right operational evidence fast — depends directly on Actian VectorAI DB.

## Key features
- Document and image ingestion
- Semantic + practical hybrid retrieval
- Grounded Q&A with citations and uncertainty
- Incident triage with probable causes and action checklist
- Similar-case explorer
- Seeded demo dataset for immediate local use
- Optional NVIDIA NIM synthesis with fully local fallback

## Local-first and offline path
The app is designed to run on a developer laptop or edge-style environment with Docker and Python.

- Actian VectorAI DB runs locally in Docker.
- Embeddings run locally by default, with a guaranteed offline hash-embedding mode available for no-network demos.
- If no cloud LLM is configured, the app still performs retrieval, evidence display, and extractive answer generation.
- NVIDIA NIM is optional and used only after retrieval for grounded synthesis.

## Technical stack
- FastAPI + Jinja + vanilla JS web app
- Actian VectorAI DB Docker image + Python client
- Local extraction: `pypdf`, `pytesseract`, `pdftoppm`
- Local embeddings: Sentence Transformers with deterministic hash fallback
- Optional grounded synthesis: NVIDIA NIM

## Demo value
The demo is immediately understandable:
1. Seed the dataset or upload a file.
2. Search semantically across operational knowledge.
3. Ask a grounded question and inspect citations.
4. Run incident triage and compare similar cases.

This creates a clean story for judges: **Actian VectorAI DB is the engine that turns messy field knowledge into fast, grounded operational decisions.**
