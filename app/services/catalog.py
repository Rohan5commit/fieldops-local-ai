from __future__ import annotations

import json
from pathlib import Path
from threading import Lock
from typing import Any


class CatalogStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write({'documents': {}, 'updated_at': None})

    def _read(self) -> dict[str, Any]:
        if not self.path.exists():
            return {'documents': {}, 'updated_at': None}
        return json.loads(self.path.read_text(encoding='utf-8'))

    def _write(self, payload: dict[str, Any]) -> None:
        self.path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding='utf-8')

    def upsert_document(self, document: dict[str, Any]) -> None:
        with self._lock:
            payload = self._read()
            payload['documents'][document['doc_id']] = document
            payload['updated_at'] = document.get('indexed_at')
            self._write(payload)

    def list_documents(self) -> list[dict[str, Any]]:
        payload = self._read()
        documents = list(payload.get('documents', {}).values())
        return sorted(documents, key=lambda item: (item.get('event_date') or '', item.get('indexed_at') or ''), reverse=True)

    def get_document(self, doc_id: str) -> dict[str, Any] | None:
        payload = self._read()
        return payload.get('documents', {}).get(doc_id)

    def get_by_source_path(self, source_path: str) -> dict[str, Any] | None:
        payload = self._read()
        for document in payload.get('documents', {}).values():
            if document.get('source_path') == source_path:
                return document
        return None

    def count(self) -> int:
        payload = self._read()
        return len(payload.get('documents', {}))
