from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.models import SearchFilters
from app.services.runtime import build_runtime


if __name__ == '__main__':
    runtime = build_runtime()
    runtime.vectorai.ensure_collection(runtime.embeddings.dimension)
    runtime.ingest.reconcile_vector_store()
    if runtime.catalog.count() == 0:
        runtime.ingest.seed_demo_data(force_reindex=True)
    hits = runtime.retrieval.search('sensor B17 blocked after reel change', SearchFilters(), top_k=3)
    if not hits:
        raise SystemExit('No search hits returned from Actian VectorAI DB')
    answer = runtime.grounding.answer('What is the first response to ALM-14?', hits)
    triage = runtime.triage.build('Packaging line trips with ALM-14 after reel change', hits)
    snapshot = {
        'documents': runtime.catalog.count(),
        'chunks': runtime.vectorai.count(),
        'top_hit': hits[0].title,
        'answer': answer.answer,
        'triage_summary': triage.summary,
    }
    print(snapshot)
