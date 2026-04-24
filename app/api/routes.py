from __future__ import annotations

import re
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse

from app.models import AskRequest, SearchFilters, SearchRequest, SystemStatus, TriageRequest

router = APIRouter()
SAFE_FILENAME_RE = re.compile(r'[^A-Za-z0-9._-]+')
MAX_UPLOAD_BYTES = 15 * 1024 * 1024



def _runtime(request: Request):
    return request.app.state.runtime



def _template_response(request: Request, template_name: str):
    runtime = _runtime(request)
    return request.app.state.templates.TemplateResponse(
        request,
        template_name,
        {
            'request': request,
            'documents': runtime.catalog.list_documents(),
            'status': _status_payload(runtime),
        },
    )


@router.get('/', response_class=HTMLResponse)
def upload_page(request: Request):
    return _template_response(request, 'index.html')


@router.get('/search', response_class=HTMLResponse)
def search_page(request: Request):
    return _template_response(request, 'search.html')


@router.get('/triage', response_class=HTMLResponse)
def triage_page(request: Request):
    return _template_response(request, 'triage.html')


@router.get('/api/status')
def status(request: Request):
    return JSONResponse(_status_payload(_runtime(request)))


@router.get('/api/documents')
def documents(request: Request):
    return JSONResponse({'documents': _runtime(request).catalog.list_documents()})


@router.get('/api/documents/{doc_id}')
def document_detail(request: Request, doc_id: str):
    document = _runtime(request).catalog.get_document(doc_id)
    if not document:
        raise HTTPException(status_code=404, detail='Document not found')
    payload = dict(document)
    raw_text = payload.get('raw_text', '')
    payload['raw_text'] = raw_text[:6000] + ('\n\n[truncated in demo view]' if len(raw_text) > 6000 else '')
    return JSONResponse(payload)


@router.post('/api/seed-demo')
def seed_demo(request: Request):
    runtime = _runtime(request)
    force_reindex = runtime.vectorai.count() == 0 and runtime.catalog.count() > 0
    results = runtime.ingest.seed_demo_data(force_reindex=force_reindex)
    return JSONResponse({'indexed': len(results), 'results': results, 'status': _status_payload(runtime)})


@router.post('/api/upload')
async def upload_files(request: Request, files: list[UploadFile] = File(...)):
    runtime = _runtime(request)
    results = []
    for file in files:
        filename = _sanitize_filename(file.filename)
        suffix = Path(filename).suffix
        file_bytes = await file.read()
        if len(file_bytes) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail=f'{filename} exceeds the 15 MB demo upload limit')
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(file_bytes)
            temp_path = Path(tmp.name)
        target = runtime.settings.upload_dir / filename
        temp_path.replace(target)
        results.append(runtime.ingest.ingest_file(target))
    return JSONResponse({'results': results, 'status': _status_payload(runtime)})


@router.post('/api/search')
async def search(request: Request):
    runtime = _runtime(request)
    payload = SearchRequest.model_validate(await request.json())
    try:
        hits = runtime.retrieval.search(payload.query, payload.filters, top_k=payload.top_k)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f'Actian VectorAI DB search is unavailable: {exc}') from exc
    return JSONResponse({'results': [hit.model_dump() for hit in hits]})


@router.post('/api/ask')
async def ask(request: Request):
    runtime = _runtime(request)
    payload = AskRequest.model_validate(await request.json())
    try:
        hits = runtime.retrieval.search(payload.question, payload.filters, top_k=payload.top_k)
        answer = runtime.grounding.answer(payload.question, hits)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f'Grounded answer path is unavailable because VectorAI retrieval failed: {exc}') from exc
    return JSONResponse(answer.model_dump())


@router.post('/api/triage')
async def triage(request: Request):
    runtime = _runtime(request)
    payload = TriageRequest.model_validate(await request.json())
    filters = SearchFilters(source_type='incident', equipment=payload.equipment)
    try:
        hits = runtime.retrieval.search(payload.issue, filters, top_k=payload.top_k)
        response = runtime.triage.build(payload.issue, hits)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f'Incident triage is unavailable because VectorAI retrieval failed: {exc}') from exc
    return JSONResponse(response.model_dump())



def _status_payload(runtime) -> dict:
    documents = runtime.catalog.count()
    try:
        version, raw_status = runtime.vectorai.health()
        chunks = runtime.vectorai.count()
        if raw_status == '0' and chunks > 0:
            label = 'Ready'
            message = 'Actian VectorAI DB is healthy and serving indexed chunks.'
            ready = True
        elif raw_status == '0' and documents == 0:
            label = 'Empty'
            message = 'Actian VectorAI DB is healthy but no documents are indexed yet.'
            ready = True
        elif raw_status == '0' and documents > 0 and chunks == 0:
            label = 'Needs reindex'
            message = 'Catalog exists but VectorAI currently has no loaded chunks. Reindex required.'
            ready = False
        else:
            label = 'Degraded'
            message = f'Actian VectorAI DB returned status code {raw_status}.'
            ready = False
    except Exception as exc:
        version = 'Unavailable'
        chunks = 0
        label = 'Degraded'
        message = f'Actian VectorAI DB health check failed: {exc}'
        ready = False

    return SystemStatus(
        vectorai_status=label,
        vectorai_version=version,
        vectorai_ready=ready,
        vectorai_message=message,
        documents=documents,
        chunks=chunks,
        embedding_backend=runtime.embeddings.active_backend,
        llm_enabled=runtime.llm.enabled,
    ).model_dump()



def _sanitize_filename(name: str) -> str:
    base = Path(name or 'upload.bin').name
    cleaned = SAFE_FILENAME_RE.sub('-', base).strip('.-')
    return cleaned or 'upload.bin'
