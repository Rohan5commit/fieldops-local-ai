from __future__ import annotations

import re
from typing import Iterable

from app.config import Settings
from app.models import AskResponse, Citation, SearchHit
from app.services.llm import NvidiaNimService


class GroundedAnswerEngine:
    def __init__(self, *, settings: Settings, llm: NvidiaNimService):
        self.settings = settings
        self.llm = llm

    def answer(self, question: str, hits: list[SearchHit]) -> AskResponse:
        citations = self._citations(hits)
        if self.llm.enabled and hits:
            try:
                payload = self.llm.chat_json(
                    system_prompt=(
                        'You are FieldOps Local AI, an industrial operations copilot. '
                        'Answer only from the supplied evidence. If evidence is weak, say so plainly. '
                        'Return strict JSON with keys answer, confidence, uncertainty, checklist.'
                    ),
                    user_prompt=self._llm_prompt(question, hits),
                )
                return AskResponse(
                    answer=payload.get('answer', '').strip(),
                    confidence=payload.get('confidence', 'medium'),
                    uncertainty=payload.get('uncertainty', ''),
                    checklist=[item.strip() for item in payload.get('checklist', []) if item.strip()][:6],
                    citations=citations,
                    used_llm=True,
                )
            except Exception:
                pass
        return self._fallback(question, hits, citations)

    def _fallback(self, question: str, hits: list[SearchHit], citations: list[Citation]) -> AskResponse:
        if not hits:
            return AskResponse(
                answer='No grounded answer available because VectorAI DB did not return any supporting evidence.',
                confidence='low',
                uncertainty='Try a more specific asset name, alarm code, or date filter.',
                checklist=['Refine the question with equipment, alarm code, or source type.'],
                citations=[],
                used_llm=False,
            )

        ranked_sentences: list[tuple[float, str]] = []
        for hit in hits[:4]:
            for sentence in re.split(r'(?<=[.!?])\s+', hit.text):
                cleaned = self._clean_snippet(sentence)
                if len(cleaned) < 20 or cleaned.startswith('#'):
                    continue
                score = self._sentence_score(question, cleaned)
                ranked_sentences.append((score, cleaned))
        ranked_sentences.sort(key=lambda item: item[0], reverse=True)
        best_sentences = [sentence for _, sentence in ranked_sentences[:3]]
        answer = ' '.join(best_sentences) if best_sentences else self._clean_snippet(hits[0].excerpt)

        checklist = self._extract_action_lines(question, hits)
        if checklist:
            answer = f"{checklist[0]} {checklist[1] if len(checklist) > 1 else ''}".strip()
        uncertainty = 'Evidence is strong across multiple retrieved chunks.' if hits[0].combined_score >= 0.65 else 'Evidence is limited; inspect the cited chunks before acting.'
        confidence = 'high' if hits[0].combined_score >= 0.72 else 'medium' if hits[0].combined_score >= 0.45 else 'low'
        return AskResponse(
            answer=answer,
            confidence=confidence,
            uncertainty=uncertainty,
            checklist=checklist,
            citations=citations,
            used_llm=False,
        )

    def _llm_prompt(self, question: str, hits: list[SearchHit]) -> str:
        evidence = []
        for index, hit in enumerate(hits[:6], start=1):
            evidence.append(
                f"[{index}] title={hit.title}; source_type={hit.source_type}; score={hit.combined_score}; citation={hit.chunk_uid}; text={hit.text}"
            )
        return (
            f'Question: {question}\n\n'
            'Evidence:\n'
            + '\n'.join(evidence)
            + '\n\nReturn JSON only.'
        )

    def _sentence_score(self, question: str, sentence: str) -> float:
        q_terms = set(re.findall(r'[a-z0-9]{2,}', question.lower()))
        s_terms = set(re.findall(r'[a-z0-9]{2,}', sentence.lower()))
        coverage = len(q_terms & s_terms) / max(1, len(q_terms))
        return coverage + min(len(sentence), 220) / 1000.0

    def _clean_snippet(self, text: str) -> str:
        text = re.sub(r'^#+\s*', '', text.strip())
        text = re.sub(r'^[-*]\s*', '', text)
        return re.sub(r'\s+', ' ', text).strip()

    def _extract_action_lines(self, question: str, hits: list[SearchHit]) -> list[str]:
        question_terms = set(re.findall(r'[a-z0-9]{2,}', question.lower()))
        ranked_actions: list[tuple[float, str]] = []
        for hit in hits[:4]:
            for line in hit.text.splitlines():
                stripped = line.strip(' -•')
                if not stripped:
                    continue
                lower = stripped.lower()
                if any(token in lower for token in ('check', 'inspect', 'verify', 'reset', 'clean', 'lockout', 'confirm', 'replace', 'stop')):
                    cleaned = self._clean_snippet(stripped)
                    line_terms = set(re.findall(r'[a-z0-9]{2,}', cleaned.lower()))
                    overlap = len(question_terms & line_terms) / max(1, len(question_terms))
                    ranked_actions.append((overlap + (0.15 if 'alm-14' in lower or 'sensor' in lower else 0.0), cleaned))
        ranked_actions.sort(key=lambda item: item[0], reverse=True)
        ordered = []
        seen = set()
        for _, action in ranked_actions:
            if action in seen:
                continue
            seen.add(action)
            ordered.append(action)
            if len(ordered) >= 5:
                break
        return ordered or ['Inspect the cited chunks and confirm equipment is safe before any intervention.']

    @staticmethod
    def _citations(hits: list[SearchHit]) -> list[Citation]:
        return [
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
