from __future__ import annotations

import re
from typing import Any

from app.core.extraction import ExtractedDocument


def _paragraphs(text: str) -> list[str]:
    blocks = [block.strip() for block in re.split(r'\n\s*\n', text) if block.strip()]
    return blocks or [text.strip()]



def chunk_document(document: ExtractedDocument, *, chunk_size: int, overlap: int) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    chunk_index = 0
    for segment in document.segments:
        blocks = _paragraphs(segment.text)
        current: list[str] = []
        current_length = 0
        for block in blocks:
            block_length = len(block)
            if current and current_length + block_length > chunk_size:
                text = '\n\n'.join(current).strip()
                chunks.append(
                    {
                        'chunk_index': chunk_index,
                        'text': text,
                        'page_label': segment.page_label,
                        'order': segment.order,
                    }
                )
                chunk_index += 1
                overlap_text = text[-overlap:].strip()
                current = [overlap_text] if overlap_text else []
                current_length = len(overlap_text)
            current.append(block)
            current_length += block_length
        if current:
            text = '\n\n'.join(current).strip()
            chunks.append(
                {
                    'chunk_index': chunk_index,
                    'text': text,
                    'page_label': segment.page_label,
                    'order': segment.order,
                }
            )
            chunk_index += 1
    return chunks
