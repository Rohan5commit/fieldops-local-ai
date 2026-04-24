from app.config import get_settings
from app.core.triage import IncidentTriageEngine
from app.models import SearchHit
from app.services.llm import NvidiaNimService


def test_triage_fallback_uses_retrieved_sections():
    engine = IncidentTriageEngine(settings=get_settings(), llm=NvidiaNimService(get_settings()))
    hit = SearchHit(
        chunk_uid='doc:chunk-000',
        doc_id='doc',
        title='Packaging line trips with ALM-14 after reel change',
        source_type='incident',
        source_path='sample-data/incidents/example.md',
        text='Probable causes\n- Sensor B17 dirty\nRecommended checks\n- Clean sensor B17 lens\nResolution\n- Re-center film roll',
        excerpt='Sensor B17 dirty',
        semantic_score=0.9,
        keyword_score=0.8,
        combined_score=0.88,
    )
    result = engine.build('ALM-14 after reel change', [hit])
    assert any('Sensor B17' in item for item in result.probable_causes)
    assert any('Clean sensor B17 lens' in item for item in result.recommended_checks)
