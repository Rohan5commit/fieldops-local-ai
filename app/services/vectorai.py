from __future__ import annotations

from typing import Any

from cortex import CortexClient, DistanceMetric
from cortex.filters import Field, Filter

from app.config import Settings


class VectorAIStore:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.address = settings.vectorai_grpc_addr
        self.collection = settings.vectorai_collection

    def _client(self) -> CortexClient:
        return CortexClient(self.address)

    def ensure_collection(self, dimension: int) -> None:
        with self._client() as client:
            client.get_or_create_collection(
                name=self.collection,
                dimension=dimension,
                distance_metric=DistanceMetric.COSINE,
            )

    def recreate_collection(self, dimension: int) -> None:
        with self._client() as client:
            if client.collection_exists(self.collection):
                client.delete_collection(self.collection)
            client.create_collection(
                name=self.collection,
                dimension=dimension,
                distance_metric=DistanceMetric.COSINE,
            )

    def health(self) -> tuple[str, str]:
        with self._client() as client:
            version, status = client.health_check()
            return version, str(status)

    def batch_upsert(self, ids: list[int], vectors: list[list[float]], payloads: list[dict[str, Any]]) -> None:
        with self._client() as client:
            client.batch_upsert(self.collection, ids, vectors, payloads)

    def flush(self) -> None:
        with self._client() as client:
            client.flush(self.collection)

    def count(self) -> int:
        with self._client() as client:
            return int(client.count(self.collection))

    def describe(self) -> dict[str, Any]:
        with self._client() as client:
            return client.describe_collection(self.collection)

    def verify_points(self, point_ids: list[int], *, expected_doc_id: str) -> bool:
        if not point_ids:
            return True
        with self._client() as client:
            for point_id in point_ids[:2]:
                _, payload = client.get(self.collection, point_id)
                if not payload or payload.get('doc_id') != expected_doc_id:
                    return False
        return True

    def search(self, query_vector: list[float], *, top_k: int, filters: dict[str, str | None] | None = None) -> list[dict[str, Any]]:
        with self._client() as client:
            filter_obj = self._build_filter(filters or {})
            if filter_obj is not None:
                results = client.search_filtered(self.collection, query_vector, filter_obj, top_k=top_k)
            else:
                results = client.search(self.collection, query_vector, top_k=top_k, with_payload=True)

            hydrated: list[dict[str, Any]] = []
            for result in results:
                payload = getattr(result, 'payload', None)
                if payload is None:
                    _, payload = client.get(self.collection, result.id)
                hydrated.append({'id': result.id, 'score': float(result.score), 'payload': payload or {}})
            return hydrated

    def _build_filter(self, filters: dict[str, str | None]) -> Filter | None:
        clauses = []
        if filters.get('source_type'):
            clauses.append(Field('source_type').eq(filters['source_type']))
        if filters.get('equipment'):
            clauses.append(Field('equipment').eq(filters['equipment']))
        if filters.get('date_from') and filters.get('date_to'):
            clauses.append(Field('event_date').between(filters['date_from'], filters['date_to']))
        elif filters.get('date_from'):
            clauses.append(Field('event_date').gte(filters['date_from']))
        elif filters.get('date_to'):
            clauses.append(Field('event_date').lte(filters['date_to']))
        if filters.get('tag'):
            clauses.append(Field('tags_text').like(filters['tag']))
        if not clauses:
            return None
        filter_obj = Filter()
        for clause in clauses:
            filter_obj.must(clause)
        return filter_obj
