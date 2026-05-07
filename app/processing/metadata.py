"""
Metadata Handler - Phase 2: Chunking
Attaches and manages metadata for chunks
"""

import json
from typing import List, Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass, field, asdict

from app.utils.logger import logger
from app.processing.chunker import TextChunk

logger = logger


@dataclass
class ChunkMetadata:
    """Extended metadata for a chunk."""
    document_id: str
    document_title: Optional[str] = None
    document_author: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    source_file: Optional[str] = None
    file_size: Optional[int] = None
    custom_fields: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ChunkMetadata':
        """Create from dictionary."""
        return cls(**data)


class MetadataManager:
    """
    Manages metadata for documents and chunks.

    Features:
    - Attach document-level metadata
    - Attach chunk-level metadata
    - Persist metadata to disk
    - Query metadata
    """

    def __init__(self, metadata_dir: Path = None):
        """
        Initialize metadata manager.

        Args:
            metadata_dir: Directory to store metadata files
        """
        from app.config import DATA_DIR
        self.metadata_dir = metadata_dir or (DATA_DIR / "metadata")
        self.metadata_dir.mkdir(parents=True, exist_ok=True)

    def attach_document_metadata(
        self,
        chunks: List[TextChunk],
        document_id: str,
        title: Optional[str] = None,
        author: Optional[str] = None,
        source_file: Optional[str] = None,
        **kwargs
    ) -> List[TextChunk]:
        """
        Attach document-level metadata to chunks.

        Args:
            chunks: List of chunks
            document_id: Document identifier
            title: Document title
            author: Document author
            source_file: Source file path
            **kwargs: Additional metadata fields

        Returns:
            Chunks with metadata attached
        """
        from datetime import datetime

        doc_metadata = ChunkMetadata(
            document_id=document_id,
            document_title=title,
            document_author=author,
            source_file=source_file,
            created_at=datetime.now().isoformat(),
            custom_fields=kwargs
        )

        for chunk in chunks:
            chunk.metadata['document'] = doc_metadata.to_dict()

        logger.info(f"Attached metadata to {len(chunks)} chunks")
        return chunks

    def attach_section_metadata(
        self,
        chunks: List[TextChunk],
        sections: List[Dict[str, Any]]
    ) -> List[TextChunk]:
        """
        Attach section information to chunks.

        Args:
            chunks: List of chunks
            sections: List of section definitions with 'start', 'end', 'title', 'level'

        Returns:
            Chunks with section metadata
        """
        for chunk in chunks:
            for section in sections:
                # Check if chunk falls within section
                if section['start'] <= chunk.char_start < section['end']:
                    chunk.metadata['section'] = {
                        'title': section.get('title'),
                        'level': section.get('level', 0),
                        'index': section.get('index')
                    }
                    break

        return chunks

    def attach_keyword_metadata(
        self,
        chunks: List[TextChunk],
        keywords: List[str],
        threshold: float = 0.3
    ) -> List[TextChunk]:
        """
        Attach keyword presence metadata.

        Args:
            chunks: List of chunks
            keywords: List of keywords to track
            threshold: Minimum keyword density

        Returns:
            Chunks with keyword metadata
        """
        for chunk in chunks:
            text_lower = chunk.text.lower()
            word_count = len(text_lower.split())

            keyword_counts = {}
            for keyword in keywords:
                keyword_lower = keyword.lower()
                count = text_lower.count(keyword_lower)
                if count > 0:
                    density = count / word_count if word_count > 0 else 0
                    if density >= threshold:
                        keyword_counts[keyword] = {
                            'count': count,
                            'density': round(density, 4)
                        }

            if keyword_counts:
                chunk.metadata['keywords'] = keyword_counts

        return chunks

    def save_document_metadata(
        self,
        document_id: str,
        metadata: Dict[str, Any],
        file_path: Optional[Path] = None
    ) -> Path:
        """
        Save document metadata to file.

        Args:
            document_id: Document identifier
            metadata: Metadata dictionary
            file_path: Optional specific file path

        Returns:
            Path to saved file
        """
        if file_path is None:
            file_path = self.metadata_dir / f"{document_id}_meta.json"

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

        logger.info(f"Saved metadata to: {file_path}")
        return file_path

    def load_document_metadata(
        self,
        document_id: str,
        file_path: Optional[Path] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Load document metadata from file.

        Args:
            document_id: Document identifier
            file_path: Optional specific file path

        Returns:
            Metadata dictionary or None if not found
        """
        if file_path is None:
            file_path = self.metadata_dir / f"{document_id}_meta.json"

        if not file_path.exists():
            return None

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load metadata: {e}")
            return None

    def save_chunk_metadata(
        self,
        document_id: str,
        chunks: List[TextChunk],
        file_path: Optional[Path] = None
    ) -> Path:
        """
        Save chunk metadata to file.

        Args:
            document_id: Document identifier
            chunks: List of chunks with metadata
            file_path: Optional specific file path

        Returns:
            Path to saved file
        """
        if file_path is None:
            file_path = self.metadata_dir / f"{document_id}_chunks.json"

        chunk_data = []
        for chunk in chunks:
            chunk_dict = {
                'chunk_id': chunk.chunk_id,
                'page_range': chunk.page_range,
                'page_start': chunk.page_start,
                'page_end': chunk.page_end,
                'char_start': chunk.char_start,
                'char_end': chunk.char_end,
                'length': chunk.length,
                'word_count': chunk.word_count,
                'section': chunk.section,
                'metadata': chunk.metadata
            }
            chunk_data.append(chunk_dict)

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(chunk_data, f, indent=2, ensure_ascii=False)

        logger.info(f"Saved {len(chunks)} chunk metadata to: {file_path}")
        return file_path

    def load_chunk_metadata(
        self,
        document_id: str,
        file_path: Optional[Path] = None
    ) -> List[Dict[str, Any]]:
        """
        Load chunk metadata from file.

        Args:
            document_id: Document identifier
            file_path: Optional specific file path

        Returns:
            List of chunk metadata dictionaries
        """
        if file_path is None:
            file_path = self.metadata_dir / f"{document_id}_chunks.json"

        if not file_path.exists():
            return []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load chunk metadata: {e}")
            return []

    def get_chunk_by_id(
        self,
        document_id: str,
        chunk_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get specific chunk metadata by ID.

        Args:
            document_id: Document identifier
            chunk_id: Chunk identifier

        Returns:
            Chunk metadata or None
        """
        chunks = self.load_chunk_metadata(document_id)
        for chunk in chunks:
            if chunk['chunk_id'] == chunk_id:
                return chunk
        return None

    def search_by_metadata(
        self,
        document_id: str,
        filters: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Search chunks by metadata filters.

        Args:
            document_id: Document identifier
            filters: Filter criteria (e.g., {'section': 'Introduction'})

        Returns:
            List of matching chunks
        """
        chunks = self.load_chunk_metadata(document_id)
        results = []

        for chunk in chunks:
            match = True
            for key, value in filters.items():
                if key not in chunk:
                    match = False
                    break
                if chunk[key] != value:
                    match = False
                    break

            if match:
                results.append(chunk)

        return results


# Global instance
metadata_manager = MetadataManager()
