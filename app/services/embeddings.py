from __future__ import annotations

import hashlib
import re
from functools import cached_property
from typing import Iterable

import numpy as np

from app.config import Settings


class EmbeddingService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.backend = settings.embedding_backend.lower()
        self._model = None
        self._active_backend = 'hash'
        self.dimension = settings.embedding_dimension

        if self.backend in {'auto', 'sentence-transformers'}:
            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(settings.embedding_model)
                if hasattr(self._model, 'get_embedding_dimension'):
                    self.dimension = int(self._model.get_embedding_dimension())
                else:
                    self.dimension = int(self._model.get_sentence_embedding_dimension())
                self._active_backend = 'sentence-transformers'
            except Exception:
                if self.backend == 'sentence-transformers':
                    raise
                self._model = None
                self._active_backend = 'hash'

    @property
    def active_backend(self) -> str:
        return self._active_backend

    def embed_texts(self, texts: Iterable[str]) -> list[list[float]]:
        items = [text.strip() for text in texts]
        if not items:
            return []
        if self._model is not None:
            vectors = self._model.encode(items, normalize_embeddings=True)
            return [vector.astype('float32').tolist() for vector in vectors]
        return [self._hash_embed(text).tolist() for text in items]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]

    def _hash_embed(self, text: str) -> np.ndarray:
        tokens = re.findall(r'[a-z0-9]{2,}', text.lower())
        vector = np.zeros(self.dimension, dtype='float32')
        if not tokens:
            return vector
        for token in tokens:
            digest = hashlib.sha256(token.encode('utf-8')).digest()
            index = int.from_bytes(digest[:4], 'big') % self.dimension
            sign = -1.0 if digest[4] % 2 else 1.0
            weight = 1.0 + min(len(token), 10) / 10.0
            vector[index] += sign * weight
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector /= norm
        return vector
