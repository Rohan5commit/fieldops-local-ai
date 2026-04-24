from __future__ import annotations

from dataclasses import dataclass

from app.config import Settings, get_settings
from app.core.grounding import GroundedAnswerEngine
from app.core.retrieval import RetrievalEngine
from app.core.triage import IncidentTriageEngine
from app.services.catalog import CatalogStore
from app.services.embeddings import EmbeddingService
from app.services.ingest import IngestionService
from app.services.llm import NvidiaNimService
from app.services.vectorai import VectorAIStore


@dataclass
class RuntimeServices:
    settings: Settings
    catalog: CatalogStore
    embeddings: EmbeddingService
    vectorai: VectorAIStore
    ingest: IngestionService
    retrieval: RetrievalEngine
    llm: NvidiaNimService
    grounding: GroundedAnswerEngine
    triage: IncidentTriageEngine



def build_runtime() -> RuntimeServices:
    settings = get_settings()
    catalog = CatalogStore(settings.catalog_path)
    embeddings = EmbeddingService(settings)
    vectorai = VectorAIStore(settings)
    retrieval = RetrievalEngine(settings=settings, embeddings=embeddings, vectorai=vectorai)
    llm = NvidiaNimService(settings)
    ingest = IngestionService(settings=settings, catalog=catalog, embeddings=embeddings, vectorai=vectorai)
    grounding = GroundedAnswerEngine(settings=settings, llm=llm)
    triage = IncidentTriageEngine(settings=settings, llm=llm)
    return RuntimeServices(
        settings=settings,
        catalog=catalog,
        embeddings=embeddings,
        vectorai=vectorai,
        ingest=ingest,
        retrieval=retrieval,
        llm=llm,
        grounding=grounding,
        triage=triage,
    )
