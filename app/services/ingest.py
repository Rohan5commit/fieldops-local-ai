from __future__ import annotations

import hashlib
import shutil
from datetime import datetime, timezone
from pathlib import Path

from app.config import Settings
from app.core.chunking import chunk_document
from app.core.extraction import extract_document, supported_file
from app.services.catalog import CatalogStore
from app.services.embeddings import EmbeddingService
from app.services.vectorai import VectorAIStore


class IngestionService:
    def __init__(self, *, settings: Settings, catalog: CatalogStore, embeddings: EmbeddingService, vectorai: VectorAIStore):
        self.settings = settings
        self.catalog = catalog
        self.embeddings = embeddings
        self.vectorai = vectorai

    def ingest_file(self, path: Path, *, copy_to_uploads: bool = False, force_reindex: bool = False) -> dict:
        source_path = self._copy_upload(path) if copy_to_uploads else path
        relative_path = str(source_path.relative_to(self.settings.base_dir))
        existing = self.catalog.get_by_source_path(relative_path)
        if existing is not None and not force_reindex:
            return {'document': existing, 'chunks_indexed': len(existing.get('chunks', [])), 'embedding_backend': self.embeddings.active_backend}

        extracted = extract_document(source_path, self.settings)
        chunks = chunk_document(extracted, chunk_size=self.settings.chunk_size, overlap=self.settings.chunk_overlap)
        prepared_chunks = [chunk for chunk in chunks if chunk['text'].strip()]
        texts = [chunk['text'] for chunk in prepared_chunks]
        vectors = self.embeddings.embed_texts(texts)
        self.vectorai.ensure_collection(self.embeddings.dimension)

        slug_seed = f"{source_path.name}-{source_path.stat().st_mtime_ns}"
        doc_hash = hashlib.sha1(slug_seed.encode('utf-8')).hexdigest()[:10]
        doc_id = f"{source_path.stem.lower().replace(' ', '-').replace('_', '-')}-{doc_hash}"
        payloads = []
        ids = []
        chunk_records = []
        for chunk, vector in zip(prepared_chunks, vectors, strict=False):
            chunk_uid = f'{doc_id}:chunk-{chunk["chunk_index"]:03d}'
            point_id = int(hashlib.sha1(chunk_uid.encode('utf-8')).hexdigest()[:15], 16)
            payload = {
                'chunk_uid': chunk_uid,
                'doc_id': doc_id,
                'title': extracted.title,
                'text': chunk['text'],
                'source_path': relative_path,
                'source_type': extracted.source_type,
                'event_date': extracted.metadata.get('event_date', ''),
                'equipment': extracted.metadata.get('equipment', ''),
                'tags': extracted.metadata.get('tags', []),
                'tags_text': ', '.join(extracted.metadata.get('tags', [])),
                'page_label': chunk.get('page_label'),
                'resolution_summary': extracted.metadata.get('resolution_summary', ''),
            }
            ids.append(point_id)
            payloads.append(payload)
            chunk_records.append(
                {
                    'chunk_uid': chunk_uid,
                    'page_label': chunk.get('page_label'),
                    'excerpt': chunk['text'][:220],
                }
            )

        if ids:
            self.vectorai.batch_upsert(ids, vectors, payloads)
            self.vectorai.flush()
            if not self.vectorai.verify_points(ids, expected_doc_id=doc_id):
                raise RuntimeError(f'Actian VectorAI DB verification failed for {doc_id}')

        indexed_at = datetime.now(timezone.utc).isoformat()
        record = {
            'doc_id': doc_id,
            'title': extracted.title,
            'source_path': relative_path,
            'source_type': extracted.source_type,
            'event_date': extracted.metadata.get('event_date') or None,
            'equipment': extracted.metadata.get('equipment') or None,
            'tags': extracted.metadata.get('tags', []),
            'indexed_at': indexed_at,
            'summary': extracted.raw_text[:260] + ('...' if len(extracted.raw_text) > 260 else ''),
            'resolution_summary': extracted.metadata.get('resolution_summary') or '',
            'raw_text': extracted.raw_text,
            'chunks': chunk_records,
        }
        self.catalog.upsert_document(record)
        return {'document': record, 'chunks_indexed': len(chunk_records), 'embedding_backend': self.embeddings.active_backend}

    def seed_demo_data(self, *, force_reindex: bool = False) -> list[dict]:
        results = []
        for path in sorted(self.settings.sample_data_dir.rglob('*')):
            if path.is_file() and supported_file(path):
                results.append(self.ingest_file(path, force_reindex=force_reindex))
        return results

    def reconcile_vector_store(self) -> dict[str, int | str]:
        catalog_docs = self.catalog.list_documents()
        if not catalog_docs:
            return {'status': 'empty-catalog', 'reindexed': 0, 'chunks': 0}

        expected_chunks = sum(len(document.get('chunks', [])) for document in catalog_docs)
        current_chunks = self.vectorai.count()
        if current_chunks >= expected_chunks and current_chunks > 0:
            return {'status': 'healthy', 'reindexed': 0, 'chunks': current_chunks}

        self.vectorai.recreate_collection(self.embeddings.dimension)
        reindexed = 0
        for document in catalog_docs:
            source_path = self.settings.base_dir / document['source_path']
            if source_path.exists() and supported_file(source_path):
                self.ingest_file(source_path, force_reindex=True)
                reindexed += 1
        return {'status': 'reindexed', 'reindexed': reindexed, 'chunks': self.vectorai.count()}

    def _copy_upload(self, path: Path) -> Path:
        destination = self.settings.upload_dir / path.name
        shutil.copy2(path, destination)
        return destination
