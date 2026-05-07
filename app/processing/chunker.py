"""
Chunker - Phase 2: Text Chunking
Splits text into chunks with metadata preservation
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from pathlib import Path

from app.utils.logger import logger
from app.config import ChunkingConfig

logger = logger


@dataclass
class TextChunk:
    """Represents a text chunk with metadata."""
    chunk_id: str
    text: str
    page_start: int
    page_end: int
    char_start: int
    char_end: int
    section: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Computed properties
    @property
    def page_range(self) -> str:
        """Get page range as string."""
        if self.page_start == self.page_end:
            return f"p{self.page_start}"
        return f"p{self.page_start}-{self.page_end}"

    @property
    def length(self) -> int:
        """Get chunk length in characters."""
        return len(self.text)

    @property
    def word_count(self) -> int:
        """Get word count."""
        return len(self.text.split())

    @property
    def is_short(self) -> bool:
        """Check if chunk is too short."""
        return self.length < 50


class TextChunker:
    """
    Splits text into chunks while preserving structure.

    Features:
    - Respect paragraph boundaries
    - Preserve sentence integrity
    - Attach metadata (page numbers, sections)
    - Handle overlap between chunks
    - Token-based sizing (approximate)
    """

    # Section headers patterns
    SECTION_PATTERNS = [
        r'^[A-Z][A-Z\s]{3,}$',  # ALL CAPS headers
        r'^Chapter\s+\d+',
        r'^\d+\.\s+[A-Z]',  # Numbered sections
        r'^Section\s+\d+',
        r'^Part\s+[IVX\d]+',
        r'^\[?[A-Z][a-z]+(\s+[A-Z][a-z]+)*\]?:?',  # Title case headers
    ]

    def __init__(self, config: ChunkingConfig = None):
        """
        Initialize text chunker.

        Args:
            config: Chunking configuration
        """
        self.config = config or ChunkingConfig()
        self.section_patterns = [re.compile(p, re.MULTILINE) for p in self.SECTION_PATTERNS]

    def chunk_text(
        self,
        text: str,
        document_id: str,
        page_mappings: Optional[List[Tuple[int, int, int]]] = None
    ) -> List[TextChunk]:
        """
        Chunk text into pieces.

        Args:
            text: Full text to chunk
            document_id: Document identifier
            page_mappings: List of (page_num, char_start, char_end) tuples

        Returns:
            List of TextChunk objects
        """
        logger.info(f"Chunking text of length {len(text)}")

        chunks = []

        # Split into paragraphs first
        paragraphs = self._split_into_paragraphs(text)

        current_chunk_text = []
        current_chunk_size = 0
        current_page_start = 1
        current_page_end = 1
        current_char_start = 0
        chunk_counter = 0

        for para_idx, paragraph in enumerate(paragraphs):
            para_length = len(paragraph)

            # Skip empty paragraphs
            if para_length < 10:
                continue

            # Check if adding this paragraph exceeds max size
            new_size = current_chunk_size + para_length + 2  # +2 for newline

            if new_size > self.config.MAX_CHUNK_LENGTH:
                # Save current chunk if not empty
                if current_chunk_text:
                    chunk = self._create_chunk(
                        chunks=current_chunk_text,
                        document_id=document_id,
                        chunk_id=f"{document_id}_chunk_{chunk_counter}",
                        page_start=current_page_start,
                        page_end=current_page_end,
                        char_start=current_char_start,
                        char_end=current_char_start + sum(len(t) for t in current_chunk_text)
                    )
                    chunks.append(chunk)
                    chunk_counter += 1

                    # Start new chunk with overlap
                    overlap_text = self._get_overlap_text(current_chunk_text)
                    current_chunk_text = [overlap_text, paragraph] if overlap_text else [paragraph]
                    current_chunk_size = len(paragraph) + (len(overlap_text) if overlap_text else 0)
                else:
                    # Paragraph alone exceeds max, split it
                    sub_chunks = self._split_long_paragraph(paragraph, document_id, chunk_counter)
                    chunks.extend(sub_chunks)
                    chunk_counter += len(sub_chunks)
                    current_chunk_text = []
                    current_chunk_size = 0
            else:
                # Check for section header
                section = self._detect_section_header(paragraph)
                current_chunk_text.append(paragraph)
                current_chunk_size = new_size

                # Update page info if mappings available
                if page_mappings:
                    for pm in page_mappings:
                        if pm[1] <= current_char_start < pm[2]:
                            current_page_start = pm[0]
                        if pm[1] < current_char_start + para_length <= pm[2]:
                            current_page_end = pm[0]

        # Don't forget the last chunk
        if current_chunk_text:
            chunk = self._create_chunk(
                chunks=current_chunk_text,
                document_id=document_id,
                chunk_id=f"{document_id}_chunk_{chunk_counter}",
                page_start=current_page_start,
                page_end=current_page_end,
                char_start=current_char_start,
                char_end=current_char_start + sum(len(t) for t in current_chunk_text)
            )
            chunks.append(chunk)

        logger.info(f"Created {len(chunks)} chunks")
        return chunks

    def chunk_pages(
        self,
        pages: List[Dict[str, Any]],
        document_id: str
    ) -> List[TextChunk]:
        """
        Chunk text from multiple pages.

        Args:
            pages: List of page dictionaries with 'page_number' and 'text' keys
            document_id: Document identifier

        Returns:
            List of TextChunk objects
        """
        chunks = []
        global_char_offset = 0
        page_mappings = []

        for page in pages:
            char_start = global_char_offset
            char_end = char_start + len(page['text'])

            page_mappings.append((
                page['page_number'],
                char_start,
                char_end
            ))

            global_char_offset = char_end + 2  # +2 for page separator

        # Concatenate all text with separators
        full_text = "\n\n".join(page['text'] for page in pages)

        # Chunk the full text
        return self.chunk_text(full_text, document_id, page_mappings)

    def _split_into_paragraphs(self, text: str) -> List[str]:
        """Split text into paragraphs."""
        # Split on double newlines or single newlines if no double found
        paragraphs = re.split(r'\n{2,}', text)

        # Also split on single newlines for continuous text
        result = []
        for para in paragraphs:
            if para.strip():
                # Check if it's actually multiple paragraphs
                sub_paras = re.split(r'(?<=[.!?])\n', para)
                result.extend([p.strip() for p in sub_paras if p.strip()])

        return result if result else [text] if text.strip() else []

    def _detect_section_header(self, text: str) -> Optional[str]:
        """
        Detect if text is a section header.

        Args:
            text: Text to check

        Returns:
            Section name if detected, None otherwise
        """
        # Check first line
        first_line = text.split('\n')[0].strip()

        # Short text at start of chunk might be a header
        if len(first_line) < 100 and len(first_line.split()) < 10:
            for pattern in self.section_patterns:
                if pattern.match(first_line):
                    return first_line

        return None

    def _split_long_paragraph(self, text: str, document_id: str, counter: int) -> List[TextChunk]:
        """
        Split a paragraph that's too long for a single chunk.

        Args:
            text: Long paragraph text
            document_id: Document identifier
            counter: Chunk counter for ID

        Returns:
            List of chunks
        """
        chunks = []
        sentences = self._split_into_sentences(text)

        current_text = []
        current_length = 0

        for sentence in sentences:
            sentence_length = len(sentence)

            if current_length + sentence_length > self.config.MAX_CHUNK_LENGTH:
                if current_text:
                    chunk_text = ' '.join(current_text)
                    chunks.append(TextChunk(
                        chunk_id=f"{document_id}_chunk_{counter}",
                        text=chunk_text,
                        page_start=1,
                        page_end=1,
                        char_start=0,
                        char_end=len(chunk_text)
                    ))
                    counter += 1

                    # Start new chunk with overlap
                    overlap = current_text[-1] if len(current_text) >= 2 else current_text[-1]
                    current_text = [overlap, sentence]
                    current_length = len(overlap) + sentence_length + 1
                else:
                    # Single sentence too long, split by words
                    words = sentence.split()
                    current_words = []
                    for word in words:
                        if current_length + len(word) > self.config.MAX_CHUNK_LENGTH:
                            if current_words:
                                chunk_text = ' '.join(current_words)
                                chunks.append(TextChunk(
                                    chunk_id=f"{document_id}_chunk_{counter}",
                                    text=chunk_text,
                                    page_start=1,
                                    page_end=1,
                                    char_start=0,
                                    char_end=len(chunk_text)
                                ))
                                counter += 1
                                current_words = [word]
                                current_length = len(word)
                            else:
                                current_words = [word]
                                current_length = len(word)
                        else:
                            current_words.append(word)
                            current_length += len(word) + 1

                    current_text = current_words
            else:
                current_text.append(sentence)
                current_length += sentence_length + 1

        # Last chunk
        if current_text:
            chunk_text = ' '.join(current_text)
            chunks.append(TextChunk(
                chunk_id=f"{document_id}_chunk_{counter}",
                text=chunk_text,
                page_start=1,
                page_end=1,
                char_start=0,
                char_end=len(chunk_text)
            ))

        return chunks

    def _create_chunk(
        self,
        chunks: List[str],
        document_id: str,
        chunk_id: str,
        page_start: int,
        page_end: int,
        char_start: int,
        char_end: int
    ) -> TextChunk:
        """Create a TextChunk from a list of text pieces."""
        text = '\n\n'.join(chunks)
        section = self._detect_section_header(text)

        return TextChunk(
            chunk_id=chunk_id,
            text=text,
            page_start=page_start,
            page_end=page_end,
            char_start=char_start,
            char_end=char_end,
            section=section,
            metadata={}
        )

    def _get_overlap_text(self, chunks: List[str]) -> Optional[str]:
        """Get overlap text from previous chunks."""
        if len(chunks) < 2:
            return None

        # Take last paragraph for overlap
        last_chunk = chunks[-1]
        last_sentences = self._split_into_sentences(last_chunk)

        # Take last 1-2 sentences for overlap
        if len(last_sentences) >= 2:
            return ' '.join(last_sentences[-2:])
        elif last_sentences:
            return last_sentences[-1]

        return None

    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        # Simple sentence splitting
        sentence_endings = re.compile(r'(?<=[.!?])\s+')
        sentences = sentence_endings.split(text)
        return [s.strip() for s in sentences if s.strip()]

    def validate_chunk(self, chunk: TextChunk) -> bool:
        """
        Validate that a chunk can answer questions alone.

        Args:
            chunk: Chunk to validate

        Returns:
            True if chunk is valid for querying
        """
        # Must have sufficient length
        if chunk.length < 50:
            return False

        # Should have complete sentences
        sentence_count = len(self._split_into_sentences(chunk.text))
        if sentence_count < 1:
            return False

        return True


# Global instance
text_chunker = TextChunker()
