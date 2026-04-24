# FieldOps Local AI

FieldOps Local AI is a **local-first multimodal operations copilot** for technicians, manufacturing teams, and field operators. Users can upload manuals, SOPs, incident reports, shift notes, and field images; the app extracts the content, chunks it, embeds it, and stores it in **Actian VectorAI DB** for semantic retrieval.

The product is designed for the **Actian VectorAI DB Build Challenge** and makes VectorAI DB the unquestionable core of the workflow:

- **Ingestion:** every source is extracted, chunked, embedded, and stored in VectorAI DB.
- **Search:** all semantic retrieval flows query VectorAI DB first.
- **Grounded Q&A:** answers are synthesized only from retrieved VectorAI evidence and always cite source chunks.
- **Incident triage:** similar incidents and troubleshooting steps are retrieved from VectorAI DB before any guidance is produced.

## Why this matters

Field teams lose time when knowledge is trapped inside PDFs, SOP binders, handover notes, and alarm screenshots. FieldOps Local AI turns that fragmented knowledge into a retrieval-first copilot that can run locally, keep working offline after setup, and still offer an optional NVIDIA NIM path for grounded synthesis. The app also performs startup reconciliation so the local catalog and Actian VectorAI DB stay in sync after restarts.

## Demo features

- Drag-and-drop ingestion for PDFs, Markdown, text files, and images
- PDF/text/image extraction with OCR fallback
- Chunking + embeddings + VectorAI storage
- Semantic + keyword-boosted retrieval
- Filters by source type, equipment, date, and tag
- Grounded Q&A with source citations and uncertainty handling
- Incident triage with probable causes, recommended checks, and action checklist
- Similar-case explorer driven by retrieved incident history
- Seeded manufacturing dataset so the demo works immediately

## Exact repo tree

```text
fieldops-local-ai/
├── README.md
├── architecture.md
├── demo-script.md
├── submission-description.md
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── app/
│   ├── config.py
│   ├── main.py
│   ├── models.py
│   ├── api/routes.py
│   ├── core/
│   │   ├── chunking.py
│   │   ├── extraction.py
│   │   ├── grounding.py
│   │   ├── retrieval.py
│   │   └── triage.py
│   ├── services/
│   │   ├── catalog.py
│   │   ├── embeddings.py
│   │   ├── ingest.py
│   │   ├── llm.py
│   │   ├── runtime.py
│   │   └── vectorai.py
│   ├── static/
│   │   ├── app.js
│   │   └── styles.css
│   └── templates/
│       ├── base.html
│       ├── index.html
│       ├── search.html
│       └── triage.html
├── scripts/
│   ├── bootstrap_vectorai.sh
│   ├── generate_sample_assets.py
│   ├── run_local.sh
│   ├── seed_demo.py
│   ├── smoke_test.py
│   └── validate_demo.py
├── sample-data/
│   ├── manuals/
│   ├── incidents/
│   ├── notes/
│   └── images/
└── tests/
    ├── test_chunking.py
    ├── test_html_routes.py
    └── test_triage.py
```

## How Actian VectorAI DB is used

### Stored in VectorAI DB
Each chunk stored in VectorAI DB includes:

- `doc_id`
- `chunk_uid`
- `title`
- `text`
- `source_type`
- `source_path`
- `event_date`
- `equipment`
- `page_label`
- `tags`
- `resolution_summary`

### Retrieval flow
1. User query is embedded locally.
2. The query vector is sent to **Actian VectorAI DB**.
3. VectorAI DB returns semantically similar chunks.
4. The app applies a lightweight keyword rerank for practical hybrid retrieval.
5. Retrieved chunks are shown directly in the UI with citations.
6. Optional NVIDIA NIM synthesis runs **only after** VectorAI retrieval and only over the retrieved evidence.

This means VectorAI DB is not a thin wrapper; it is the primary retrieval and reasoning substrate for the product.

## Local run steps

### 1) Start Actian VectorAI DB
```bash
./scripts/bootstrap_vectorai.sh
```

If you prefer Compose and have the plugin installed, `docker compose up -d vectoraidb` is also included via `docker-compose.yml`.

### 2) Create the Python environment
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3) Generate demo assets and seed the dataset
```bash
python scripts/generate_sample_assets.py
python scripts/seed_demo.py
```

### 4) Launch the web app
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Then open `http://localhost:8000`.

## Optional NVIDIA NIM path

Set `NVIDIA_API_KEY` to enable grounded synthesis over retrieved evidence:

```bash
export NVIDIA_API_KEY=your_key_here
```

Core retrieval still works without any external model. If no LLM is configured, the app falls back to extractive grounded answers and heuristically built triage checklists. For a guaranteed no-network run, set `FIELDOPS_EMBEDDING_BACKEND=hash`; for stronger local semantic quality, keep the default `auto` path after the embedding model has been cached once.

NVIDIA’s official NIM docs describe the hosted LLM endpoint as `https://integrate.api.nvidia.com/v1/chat/completions` and note that it is OpenAI-compatible for chat completions.

## Demo dataset

The seeded demo set includes:
- Packaging line SOPs and alarm-response manual
- Compressor troubleshooting guide
- Hydraulic overtemperature reference
- Historical incident reports
- Shift-handover and calibration notes
- OCR-friendly alarm-panel images

## Validation

### Unit tests
```bash
pytest
```

### Smoke test
```bash
python scripts/smoke_test.py
```

### Full demo validation
```bash
python scripts/validate_demo.py
```

This writes fresh proof artifacts to `artifacts/validation-summary.txt`, `artifacts/validation-summary.json`, and `artifacts/validation-app.log`.

## Challenge alignment

- **Use of Actian VectorAI DB:** central ingestion, storage, metadata filtering, semantic retrieval, grounded evidence flow
- **Real-world impact:** speeds field troubleshooting and preserves operational knowledge
- **Technical execution:** multimodal ingest, local-first runtime, offline fallback, optional grounded synthesis
- **Demo quality:** seeded dataset, clear UI flow, visible citations, obvious VectorAI centrality
