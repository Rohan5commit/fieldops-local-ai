from __future__ import annotations

import re
from collections import OrderedDict

from app.config import Settings
from app.models import Citation, SearchHit, SimilarCase, TriageResponse
from app.services.llm import NvidiaNimService


class IncidentTriageEngine:
    def __init__(self, *, settings: Settings, llm: NvidiaNimService):
        self.settings = settings
        self.llm = llm

    def build(self, issue: str, hits: list[SearchHit]) -> TriageResponse:
        citations = [
            Citation(
                chunk_uid=hit.chunk_uid,
                title=hit.title,
                excerpt=hit.excerpt,
                source_type=hit.source_type,
                page_label=hit.page_label,
                score=hit.combined_score,
            )
            for hit in hits[:4]
        ]
        similar_cases = self._similar_cases(hits)
        if self.llm.enabled and hits:
            try:
                payload = self.llm.chat_json(
                    system_prompt=(
                        'You are an industrial incident triage copilot. Use only retrieved evidence. '
                        'Return strict JSON with keys summary, confidence, probable_causes, recommended_checks, action_checklist.'
                    ),
                    user_prompt=self._llm_prompt(issue, hits),
                )
                return TriageResponse(
                    summary=payload.get('summary', '').strip(),
                    confidence=payload.get('confidence', 'medium'),
                    probable_causes=[item.strip() for item in payload.get('probable_causes', []) if item.strip()][:5],
                    recommended_checks=[item.strip() for item in payload.get('recommended_checks', []) if item.strip()][:6],
                    action_checklist=[item.strip() for item in payload.get('action_checklist', []) if item.strip()][:6],
                    similar_cases=similar_cases,
                    citations=citations,
                    used_llm=True,
                )
            except Exception:
                pass
        return self._fallback(issue, hits, similar_cases, citations)

    def _fallback(self, issue: str, hits: list[SearchHit], similar_cases: list[SimilarCase], citations: list[Citation]) -> TriageResponse:
        if not hits:
            return TriageResponse(
                summary='No similar incidents or manuals were retrieved from Actian VectorAI DB.',
                confidence='low',
                probable_causes=['Insufficient evidence to identify likely causes.'],
                recommended_checks=['Broaden the search with equipment, alarm code, or subsystem terms.'],
                action_checklist=['Collect more incident details before recommending action.'],
                similar_cases=[],
                citations=[],
                used_llm=False,
            )

        probable_causes = self._extract_section_lines(hits, ('probable cause', 'likely cause', 'root cause'))
        checks = self._extract_section_lines(hits, ('recommended checks', 'inspection steps', 'checks'))
        checklist = self._extract_section_lines(hits, ('checklist', 'resolution', 'corrective action', 'immediate actions'))

        if not probable_causes:
            probable_causes = [hit.excerpt for hit in hits[:2]]
        if not checks:
            checks = ['Inspect the top cited incident and compare alarm conditions, contamination, and recent maintenance activity.']
        if not checklist:
            checklist = ['Stabilize the asset, verify lockout requirements, and execute the recommended checks in order.']

        summary = (
            f"Closest evidence points to {hits[0].title}. "
            f"Top retrieved chunks emphasize {', '.join(probable_causes[:2]).lower()}."
        )
        confidence = 'high' if hits[0].combined_score >= 0.72 else 'medium' if hits[0].combined_score >= 0.45 else 'low'
        return TriageResponse(
            summary=summary,
            confidence=confidence,
            probable_causes=probable_causes[:5],
            recommended_checks=checks[:6],
            action_checklist=checklist[:6],
            similar_cases=similar_cases,
            citations=citations,
            used_llm=False,
        )

    def _extract_section_lines(self, hits: list[SearchHit], headings: tuple[str, ...]) -> list[str]:
        collected: list[str] = []
        for hit in hits[:5]:
            current_heading = None
            for line in hit.text.splitlines():
                stripped = line.strip()
                lowered = stripped.lower().strip(':')
                if any(heading in lowered for heading in headings):
                    current_heading = lowered
                    continue
                if current_heading and stripped.startswith(('-', '*')):
                    collected.append(stripped.lstrip('-* ').strip())
                elif current_heading and stripped and not stripped.startswith('#'):
                    collected.append(stripped)
                elif stripped.startswith('#'):
                    current_heading = None
        return list(OrderedDict.fromkeys(item for item in collected if item))

    def _similar_cases(self, hits: list[SearchHit]) -> list[SimilarCase]:
        cases: list[SimilarCase] = []
        seen: set[str] = set()
        for hit in hits:
            if hit.doc_id in seen:
                continue
            seen.add(hit.doc_id)
            related = [candidate for candidate in hits if candidate.doc_id == hit.doc_id]
            resolution = next((self._extract_resolution(candidate.text) for candidate in related if self._extract_resolution(candidate.text) and 'Incident report' not in self._extract_resolution(candidate.text)), None)
            resolution = resolution or self._extract_resolution(hit.text)
            cases.append(
                SimilarCase(
                    title=hit.title,
                    score=hit.combined_score,
                    resolution=resolution,
                    source_path=hit.source_path,
                    event_date=hit.event_date,
                )
            )
            if len(cases) >= 4:
                break
        return cases

    @staticmethod
    def _extract_resolution(text: str) -> str:
        lines = text.splitlines()
        capture = False
        collected: list[str] = []
        for line in lines:
            stripped = line.strip()
            lowered = stripped.lower()
            if 'resolution' in lowered or 'corrective action' in lowered:
                capture = True
                continue
            if capture and stripped.startswith('#'):
                break
            if capture and stripped:
                collected.append(stripped.lstrip('-* ').strip())
                if len(collected) >= 2:
                    break
        if collected:
            return ' '.join(collected)
        return text[:180] + ('...' if len(text) > 180 else '')

    def _llm_prompt(self, issue: str, hits: list[SearchHit]) -> str:
        evidence = []
        for index, hit in enumerate(hits[:6], start=1):
            evidence.append(
                f"[{index}] title={hit.title}; citation={hit.chunk_uid}; type={hit.source_type}; score={hit.combined_score}; text={hit.text}"
            )
        return f'Issue: {issue}\n\nEvidence:\n' + '\n'.join(evidence) + '\n\nReturn JSON only.'
