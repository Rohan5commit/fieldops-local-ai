from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.services.runtime import build_runtime


if __name__ == "__main__":
    runtime = build_runtime()
    runtime.vectorai.ensure_collection(runtime.embeddings.dimension)
    force_reindex = runtime.vectorai.count() == 0 and runtime.catalog.count() > 0
    results = runtime.ingest.seed_demo_data(force_reindex=force_reindex)
    print(f"Indexed {len(results)} demo sources into Actian VectorAI DB")
