from __future__ import annotations

import re
from typing import Any

from rapidfuzz import fuzz

from app.config import Settings
from app.models import SearchFilters, SearchHit
from app.services.embeddings import EmbeddingService
from app.services.vectorai import VectorAIStore


class RetrievalEngine:
    def __init__(self, *, settings: Settings, embeddings: EmbeddingService, vectorai: VectorAIStore):
        self.settings = settings
        self.embeddings = embeddings
        self.vectorai = vectorai

    def search(self, query: str, filters: SearchFilters, *, top_k: int | None = None) -> list[SearchHit]:
        top_k = top_k or self.settings.default_top_k
        query_vector = self.embeddings.embed_query(query)
        raw_results = self.vectorai.search(query_vector, top_k=max(top_k * 3, 12), filters=filters.model_dump())
        query_terms = set(self._tokenize(query))
        semantic_scores = [item['score'] for item in raw_results] or [0.0]
        score_min = min(semantic_scores)
        score_max = max(semantic_scores)

        hits: list[SearchHit] = []
        for item in raw_results:
            payload = item['payload']
            semantic_norm = 1.0 if score_max == score_min else (item['score'] - score_min) / (score_max - score_min)
            keyword_score = self._keyword_score(query, query_terms, payload.get('text', ''))
            combined_score = round((semantic_norm * 0.74) + (keyword_score * 0.26), 4)
            hits.append(
                SearchHit(
                    chunk_uid=payload.get('chunk_uid', str(item['id'])),
                    doc_id=payload.get('doc_id', ''),
                    title=payload.get('title', 'Untitled source'),
                    source_type=payload.get('source_type', 'text'),
                    source_path=payload.get('source_path', ''),
                    text=payload.get('text', ''),
                    excerpt=(payload.get('text', '')[:260] + '...') if len(payload.get('text', '')) > 260 else payload.get('text', ''),
                    event_date=payload.get('event_date') or None,
                    equipment=payload.get('equipment') or None,
                    page_label=payload.get('page_label') or None,
                    semantic_score=round(float(item['score']), 4),
                    keyword_score=round(keyword_score, 4),
                    combined_score=combined_score,
                    tags=payload.get('tags', []),
                )
            )
        hits.sort(key=lambda hit: hit.combined_score, reverse=True)
        return hits[:top_k]

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return re.findall(r'[a-z0-9]{2,}', text.lower())

    def _keyword_score(self, query: str, query_terms: set[str], text: str) -> float:
        tokens = set(self._tokenize(text))
        if not query_terms:
            return 0.0
        coverage = len(tokens & query_terms) / len(query_terms)
        fuzzy = fuzz.partial_ratio(query.lower(), text.lower()) / 100.0
        return round((coverage * 0.65) + (fuzzy * 0.35), 4)
