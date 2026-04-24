from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes import router
from app.services.runtime import build_runtime


@asynccontextmanager
async def lifespan(app: FastAPI):
    runtime = build_runtime()
    app.state.runtime = runtime
    app.state.templates = Jinja2Templates(directory=str(runtime.settings.base_dir / 'app' / 'templates'))
    runtime.vectorai.ensure_collection(runtime.embeddings.dimension)
    runtime.startup_reconcile = runtime.ingest.reconcile_vector_store()
    yield


app = FastAPI(title='FieldOps Local AI', lifespan=lifespan)
app.include_router(router)
app.mount('/static', StaticFiles(directory='app/static'), name='static')
