from pathlib import Path

from app.core.chunking import chunk_document
from app.core.extraction import ExtractedDocument, ExtractedSegment


def test_chunk_document_splits_large_blocks():
    document = ExtractedDocument(
        title='Test Doc',
        source_path=Path('sample.txt'),
        source_type='text',
        raw_text='Paragraph one.\n\n' + ('alpha beta gamma ' * 150),
        segments=[ExtractedSegment(order=1, text='Paragraph one.\n\n' + ('alpha beta gamma ' * 150), page_label='Page 1')],
        metadata={},
    )
    chunks = chunk_document(document, chunk_size=300, overlap=40)
    assert len(chunks) >= 2
    assert all(chunk['text'] for chunk in chunks)
