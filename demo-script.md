# Demo script

## Goal
Show that FieldOps Local AI is a serious operations tool whose engine is **Actian VectorAI DB**.

## 3-minute flow

1. **[Open dashboard]**
   - “This is FieldOps Local AI, a local-first operations copilot for manuals, SOPs, incidents, notes, and field images.”
   - “The status bar shows when Actian VectorAI DB is healthy, how many chunks are loaded, and whether the demo is in fully local mode.”
   - “The core of the system is Actian VectorAI DB. Every operational chunk is embedded, stored, filtered, and retrieved from VectorAI DB.”

2. **[Show upload page]**
   - “I can drag in PDFs, Markdown SOPs, incident reports, shift notes, and alarm-panel images.”
   - “The app extracts text, runs OCR if needed, chunks the content, embeds it, and stores it in Actian VectorAI DB with metadata like equipment, source type, and date.”
   - Click **Seed demo dataset** if starting fresh.

3. **[Switch to Search & Grounded Q&A]**
   - Search: `sensor B17 blocked after reel change`
   - “This hybrid result list is coming from VectorAI DB semantic retrieval, with a small keyword rerank for better operator ergonomics.”
   - Click the top result to open the source viewer.
   - “The UI shows the exact source chunk behind each result, not just a generated summary.”

4. **[Ask grounded question]**
   - Ask: `What is the recommended first response to ALM-14 on the PX-200 line?`
   - “The answer is grounded in retrieved evidence only. If the evidence is weak, the app says so instead of hallucinating.”
   - Call out citations and checklist.

5. **[Switch to Incident Triage]**
   - Triage prompt: `Packaging line keeps tripping after film roll change. Alarm says sensor B17 blocked and motor current spikes after reset.`
   - “This is where Actian VectorAI DB really becomes the engine. The app pulls similar incidents and troubleshooting chunks, then generates probable causes, recommended checks, and an operator checklist.”
   - Highlight similar cases and score.

6. **[Close with architecture point]**
   - “The important thing is that Actian VectorAI DB is not bolted on. It is the primary knowledge index, retrieval system, and evidence layer for every high-value workflow in the product.”
   - “The app runs locally, works without a cloud LLM, and can optionally use NVIDIA NIM for stronger grounded synthesis.”
