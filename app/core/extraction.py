from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytesseract
from PIL import Image
from pypdf import PdfReader

from app.config import Settings

SUPPORTED_SUFFIXES = {'.pdf', '.txt', '.md', '.markdown', '.log', '.png', '.jpg', '.jpeg', '.webp'}
OCR_FIXUPS = {
    'SENSORBI7': 'SENSOR B17',
    'VERIFYCLOSED': 'VERIFY CLOSED',
    'PX20': 'PX-200',
    'ALMI4': 'ALM-14',
}


@dataclass
class ExtractedSegment:
    order: int
    text: str
    page_label: str | None = None


@dataclass
class ExtractedDocument:
    title: str
    source_path: Path
    source_type: str
    raw_text: str
    segments: list[ExtractedSegment]
    metadata: dict[str, Any]


FRONTMATTER_RE = re.compile(r'^---\n(.*?)\n---\n', re.DOTALL)


def supported_file(path: Path) -> bool:
    return path.suffix.lower() in SUPPORTED_SUFFIXES



def _normalize_text(text: str) -> str:
    text = text.replace('\x00', ' ')
    text = re.sub(r'\r\n?', '\n', text)
    for source, target in OCR_FIXUPS.items():
        text = re.sub(source, target, text, flags=re.IGNORECASE)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()



def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    metadata: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ':' not in line:
            continue
        key, value = line.split(':', 1)
        metadata[key.strip()] = value.strip()
    return metadata, text[match.end():]



def _title_from_path(path: Path, metadata: dict[str, str]) -> str:
    if metadata.get('title'):
        return metadata['title']
    return path.stem.replace('_', ' ').replace('-', ' ').title()



def _infer_source_type(path: Path, metadata: dict[str, str]) -> str:
    if metadata.get('source_type'):
        return metadata['source_type']
    suffix = path.suffix.lower()
    if suffix == '.pdf':
        return 'pdf'
    if suffix in {'.png', '.jpg', '.jpeg', '.webp'}:
        return 'image'
    parent_name = path.parent.name.lower()
    if 'incident' in parent_name:
        return 'incident'
    if 'note' in parent_name:
        return 'note'
    if suffix in {'.md', '.markdown'}:
        return 'markdown'
    return 'text'



def _extract_pdf(path: Path, settings: Settings) -> list[ExtractedSegment]:
    reader = PdfReader(str(path))
    segments: list[ExtractedSegment] = []
    for idx, page in enumerate(reader.pages, start=1):
        text = _normalize_text(page.extract_text() or '')
        if len(text) < 40 and shutil.which('pdftoppm'):
            image_prefix = settings.rendered_pages_dir / f'{path.stem}-page-{idx}'
            subprocess.run(['pdftoppm', '-f', str(idx), '-singlefile', '-png', str(path), str(image_prefix)], check=False, capture_output=True)
            image_path = image_prefix.with_suffix('.png')
            if image_path.exists():
                text = _normalize_text(pytesseract.image_to_string(Image.open(image_path)))
        segments.append(ExtractedSegment(order=idx, text=text, page_label=f'Page {idx}'))
    return segments



def _extract_image(path: Path) -> list[ExtractedSegment]:
    image = Image.open(path)
    text = _normalize_text(pytesseract.image_to_string(image))
    return [ExtractedSegment(order=1, text=text, page_label='Image OCR')]



def extract_document(path: Path, settings: Settings) -> ExtractedDocument:
    suffix = path.suffix.lower()
    if suffix == '.pdf':
        metadata = {}
        segments = _extract_pdf(path, settings)
        raw_text = '\n\n'.join(segment.text for segment in segments if segment.text)
    elif suffix in {'.png', '.jpg', '.jpeg', '.webp'}:
        metadata = {}
        segments = _extract_image(path)
        raw_text = '\n\n'.join(segment.text for segment in segments)
    else:
        text = path.read_text(encoding='utf-8')
        metadata, body = _parse_frontmatter(text)
        raw_text = _normalize_text(body)
        segments = [ExtractedSegment(order=1, text=raw_text)]

    metadata.setdefault('event_date', metadata.get('date', ''))
    if metadata.get('tags'):
        metadata['tags'] = [part.strip() for part in metadata['tags'].split(',') if part.strip()]
    else:
        metadata['tags'] = []
    metadata.setdefault('equipment', '')
    metadata.setdefault('resolution_summary', '')
    title = _title_from_path(path, metadata)

    return ExtractedDocument(
        title=title,
        source_path=path,
        source_type=_infer_source_type(path, metadata),
        raw_text=raw_text,
        segments=segments,
        metadata=metadata,
    )
