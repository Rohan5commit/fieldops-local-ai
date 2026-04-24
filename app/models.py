from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SearchFilters(BaseModel):
    source_type: str | None = None
    equipment: str | None = None
    date_from: str | None = None
    date_to: str | None = None
    tag: str | None = None


class SearchRequest(BaseModel):
    query: str = Field(min_length=2)
    top_k: int = 8
    filters: SearchFilters = Field(default_factory=SearchFilters)


class SearchHit(BaseModel):
    chunk_uid: str
    doc_id: str
    title: str
    source_type: str
    source_path: str
    text: str
    excerpt: str
    event_date: str | None = None
    equipment: str | None = None
    page_label: str | None = None
    semantic_score: float
    keyword_score: float
    combined_score: float
    tags: list[str] = Field(default_factory=list)


class Citation(BaseModel):
    chunk_uid: str
    title: str
    excerpt: str
    source_type: str
    page_label: str | None = None
    score: float


class AskRequest(BaseModel):
    question: str = Field(min_length=4)
    filters: SearchFilters = Field(default_factory=SearchFilters)
    top_k: int = 6


class AskResponse(BaseModel):
    answer: str
    confidence: str
    uncertainty: str
    checklist: list[str]
    citations: list[Citation]
    used_llm: bool


class TriageRequest(BaseModel):
    issue: str = Field(min_length=4)
    equipment: str | None = None
    severity: str | None = None
    top_k: int = 6


class SimilarCase(BaseModel):
    title: str
    score: float
    resolution: str
    source_path: str
    event_date: str | None = None


class TriageResponse(BaseModel):
    summary: str
    confidence: str
    probable_causes: list[str]
    recommended_checks: list[str]
    action_checklist: list[str]
    similar_cases: list[SimilarCase]
    citations: list[Citation]
    used_llm: bool


class UploadResult(BaseModel):
    document: dict[str, Any]
    chunks_indexed: int
    embedding_backend: str


class SystemStatus(BaseModel):
    vectorai_status: str
    vectorai_version: str
    vectorai_ready: bool
    vectorai_message: str
    documents: int
    chunks: int
    embedding_backend: str
    llm_enabled: bool
