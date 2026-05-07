"""
PDF Intelligence System - Processing Package
Phase 2-3: Chunking and Embeddings
"""

from app.processing.chunker import TextChunker, TextChunk, text_chunker
from app.processing.metadata import MetadataManager, ChunkMetadata, metadata_manager
from app.processing.embedder import Embedder, embedder

__all__ = [
    # Chunker
    'TextChunker',
    'TextChunk',
    'text_chunker',
    # Metadata
    'MetadataManager',
    'ChunkMetadata',
    'metadata_manager',
    # Embedder
    'Embedder',
    'embedder',
]
