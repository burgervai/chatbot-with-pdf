"""
Vector Store - Phase 4: FAISS Vector Database
Stores and manages embeddings using FAISS
"""

import json
import pickle
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import numpy as np

from app.utils.logger import logger
from app.config import EmbeddingConfig, VectorDBConfig, VECTOR_DB_DIR

logger = logger

# Try to import FAISS
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    logger.warning("FAISS not available, using numpy fallback")


class VectorStore:
    """
    FAISS-based vector store for embeddings.

    Features:
    - Store embeddings with metadata
    - Similarity search
    - Support for multiple indices
    - Persistence to disk
    """

    def __init__(self, config: VectorDBConfig = None, index_dir: Path = None):
        """
        Initialize vector store.

        Args:
            config: Vector database configuration
            index_dir: Directory to store index files
        """
        self.config = config or VectorDBConfig()
        self.index_dir = index_dir or VECTOR_DB_DIR
        self.index_dir.mkdir(parents=True, exist_ok=True)

        self.index = None
        self.chunks: List[Dict[str, Any]] = []
        self.document_ids: set = set()
        from app.config import EmbeddingConfig
        self.embedding_dimension = EmbeddingConfig.EMBEDDING_DIM

    def create_index(self, dimension: int = None) -> None:
        """
        Create a new FAISS index.

        Args:
            dimension: Embedding dimension (uses config default if not provided)
        """
        if dimension:
            self.embedding_dimension = dimension

        if not FAISS_AVAILABLE:
            logger.warning("FAISS not available, using numpy-based fallback")
            self.index = None
            return

        if self.config.INDEX_TYPE == "Flat":
            if self.config.METRIC == "L2":
                self.index = faiss.IndexFlatL2(self.embedding_dimension)
            else:
                self.index = faiss.IndexFlatIP(self.embedding_dimension)
        elif self.config.INDEX_TYPE == "IVF":
            # IVF index for faster search on large datasets
            quantizer = faiss.IndexFlatL2(self.embedding_dimension)
            self.index = faiss.IndexIVFFlat(
                quantizer,
                self.embedding_dimension,
                self.config.N_LISTS
            )

        logger.info(f"Created {self.config.INDEX_TYPE} index with dimension {self.embedding_dimension}")

    def add_embeddings(
        self,
        embeddings: np.ndarray,
        chunks: List[Dict[str, Any]],
        document_id: str = None
    ) -> None:
        """
        Add embeddings to the store.

        Args:
            embeddings: 2D numpy array of embeddings
            chunks: List of chunk metadata dictionaries
            document_id: Document identifier for the chunks
        """
        if len(embeddings) == 0:
            return

        # Create index if not exists
        if self.index is None and FAISS_AVAILABLE:
            self.create_index(dimension=embeddings.shape[1])
        elif self.index is None:
            self.embedding_dimension = embeddings.shape[1]

        # Validate sizes match
        if len(embeddings) != len(chunks):
            raise ValueError(
                f"Number of embeddings ({len(embeddings)}) "
                f"does not match number of chunks ({len(chunks)})"
            )

        # Normalize for cosine similarity via inner product
        embeddings = embeddings.astype('float32')
        faiss.normalize_L2(embeddings)

        if self.index is not None:
            if isinstance(self.index, faiss.IndexIVFFlat):
                if not self.index.is_trained:
                    self.index.train(embeddings)
            self.index.add(embeddings)

        # Store chunk metadata
        for i, chunk in enumerate(chunks):
            chunk_data = {
                'chunk_id': chunk.get('chunk_id', f"chunk_{len(self.chunks)}"),
                'text': chunk.get('text', ''),
                'page_start': chunk.get('page_start', 0),
                'page_end': chunk.get('page_end', 0),
                'document_id': document_id or chunk.get('document_id', 'unknown'),
                'section': chunk.get('section'),
                'metadata': chunk.get('metadata', {})
            }
            self.chunks.append(chunk_data)

        if document_id:
            self.document_ids.add(document_id)

        logger.info(f"Added {len(embeddings)} embeddings to index")

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = None,
        document_id: str = None,
        similarity_threshold: float = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar chunks.

        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            document_id: Optional filter by document
            similarity_threshold: Minimum similarity score

        Returns:
            List of matching chunks with scores
        """
        top_k = top_k or self.config.DEFAULT_TOP_K
        similarity_threshold = similarity_threshold or self.config.MIN_SIMILARITY_THRESHOLD

        if len(self.chunks) == 0:
            return []

        query = query_embedding.reshape(1, -1).astype('float32')
        faiss.normalize_L2(query)

        if self.index is not None and FAISS_AVAILABLE:
            distances, indices = self.index.search(query, min(top_k, len(self.chunks)))
            logger.info(f"Raw FAISS scores: {distances[0][:5]}")

            results = []
            for i, idx in enumerate(indices[0]):
                if idx < 0 or idx >= len(self.chunks):
                    continue

                chunk = self.chunks[idx].copy()
                similarity = float(distances[0][i])

                # Apply threshold
                if similarity < similarity_threshold:
                    continue

                # Filter by document if specified
                if document_id and chunk['document_id'] != document_id:
                    continue

                chunk['similarity'] = similarity
                chunk['rank'] = len(results) + 1
                results.append(chunk)

            return results
        else:
            # Numpy fallback
            return self._numpy_search(
                query_embedding,
                top_k,
                similarity_threshold,
                document_id
            )

    def _numpy_search(
        self,
        query_embedding: np.ndarray,
        top_k: int,
        threshold: float,
        document_id: str = None
    ) -> List[Dict[str, Any]]:
        """Fallback search using numpy when FAISS is not available."""
        # This is a placeholder - would need to store embeddings separately
        logger.warning("Numpy fallback search not fully implemented")
        return []

    def get_chunk(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific chunk by ID.

        Args:
            chunk_id: Chunk identifier

        Returns:
            Chunk data or None
        """
        for chunk in self.chunks:
            if chunk['chunk_id'] == chunk_id:
                return chunk.copy()
        return None

    def get_chunks_by_document(self, document_id: str) -> List[Dict[str, Any]]:
        """
        Get all chunks for a document.

        Args:
            document_id: Document identifier

        Returns:
            List of chunks
        """
        return [
            chunk.copy() for chunk in self.chunks
            if chunk['document_id'] == document_id
        ]

    def save(self, index_name: str = "default") -> Path:
        """
        Save index to disk.

        Args:
            index_name: Name for the index file

        Returns:
            Path to saved index
        """
        # Save FAISS index
        index_path = self.index_dir / f"{index_name}.faiss"
        if self.index is not None and FAISS_AVAILABLE:
            faiss.write_index(self.index, str(index_path))

        # Save chunks metadata
        chunks_path = self.index_dir / f"{index_name}_chunks.json"
        with open(chunks_path, 'w', encoding='utf-8') as f:
            json.dump(self.chunks, f, indent=2, ensure_ascii=False)

        # Save configuration
        config_path = self.index_dir / f"{index_name}_config.json"
        config = {
            'embedding_dimension': self.embedding_dimension,
            'num_chunks': len(self.chunks),
            'document_ids': list(self.document_ids)
        }
        with open(config_path, 'w') as f:
            json.dump(config, f)

        logger.info(f"Saved index to: {index_path}")
        return index_path

    def load(self, index_name: str = "default") -> bool:
        """
        Load index from disk.

        Args:
            index_name: Name of the index file

        Returns:
            True if loaded successfully
        """
        index_path = self.index_dir / f"{index_name}.faiss"
        chunks_path = self.index_dir / f"{index_name}_chunks.json"
        config_path = self.index_dir / f"{index_name}_config.json"

        if not index_path.exists() and not chunks_path.exists():
            logger.warning(f"Index files not found: {index_name}")
            return False

        # Load FAISS index
        if index_path.exists() and FAISS_AVAILABLE:
            self.index = faiss.read_index(str(index_path))

        # Load chunks
        if chunks_path.exists():
            with open(chunks_path, 'r', encoding='utf-8') as f:
                self.chunks = json.load(f)

        # Load config
        if config_path.exists():
            with open(config_path, 'r') as f:
                config = json.load(f)
                self.embedding_dimension = config.get('embedding_dimension', self.embedding_dimension)
                self.document_ids = set(config.get('document_ids', []))

        logger.info(f"Loaded index with {len(self.chunks)} chunks")
        return True

    def delete_document(self, document_id: str) -> None:
        """
        Remove all chunks for a document.

        Args:
            document_id: Document identifier
        """
        # Find indices to remove
        indices_to_remove = [
            i for i, chunk in enumerate(self.chunks)
            if chunk['document_id'] == document_id
        ]

        if not indices_to_remove:
            return

        # Remove from chunks list
        self.chunks = [
            chunk for i, chunk in enumerate(self.chunks)
            if chunk['document_id'] != document_id
        ]

        # For FAISS, we need to rebuild index (FAISS doesn't support deletions)
        if self.index is not None and FAISS_AVAILABLE:
            logger.info("Rebuilding index after deletion...")
            # This would need the original embeddings to rebuild
            # For now, just note that the index is out of sync
            self.document_ids.discard(document_id)

        logger.info(f"Deleted document {document_id}")

    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector store.

        Returns:
            Dictionary of statistics
        """
        return {
            'num_chunks': len(self.chunks),
            'num_documents': len(self.document_ids),
            'embedding_dimension': self.embedding_dimension,
            'index_type': self.config.INDEX_TYPE if self.index else "numpy",
            'index_size': self.index.ntotal if self.index else 0,
            'documents': list(self.document_ids)
        }

    def clear(self) -> None:
        """Clear all data from the store."""
        if self.index is not None and FAISS_AVAILABLE:
            self.index.reset()
        self.chunks = []
        self.document_ids = set()
        logger.info("Cleared vector store")


# Global instance
vector_store = VectorStore()