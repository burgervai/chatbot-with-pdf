"""
Embedder - Phase 3: Sentence-BERT Embeddings
Generates embeddings for text chunks
"""

from typing import List, Optional, Tuple, Union
from pathlib import Path
import numpy as np

from app.utils.logger import logger
from app.utils.cache import embedding_cache
from app.config import EmbeddingConfig

logger = logger

# Try to import sentence-transformers
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    logger.warning("sentence-transformers not available, using fallback embeddings")


class Embedder:
    """
    Generates embeddings for text using Sentence-BERT.

    Features:
    - Batch processing
    - Caching
    - GPU support (if available)
    - Fallback for when sentence-transformers is not available
    """

    def __init__(self, config: EmbeddingConfig = None):
        """
        Initialize embedder.

        Args:
            config: Embedding configuration
        """
        self.config = config or EmbeddingConfig()
        self.model = None
        self.embedding_dimension = self.config.EMBEDDING_DIM

        if SENTENCE_TRANSFORMERS_AVAILABLE:
            self._load_model()

    def _load_model(self) -> None:
        """Load the Sentence-BERT model."""
        try:
            logger.info(f"Loading embedding model: {self.config.MODEL_NAME}")
            self.model = SentenceTransformer(
                self.config.MODEL_NAME,
                device=self.config.DEVICE
            )
            self.embedding_dimension = self.model.get_sentence_embedding_dimension()
            logger.info(f"Model loaded. Embedding dimension: {self.embedding_dimension}")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            self.model = None

    def is_available(self) -> bool:
        """Check if embedding model is available."""
        return self.model is not None

    def embed_text(self, text: str, use_cache: bool = True) -> np.ndarray:
        """
        Generate embedding for a single text.

        Args:
            text: Text to embed
            use_cache: Whether to use cached embedding

        Returns:
            Embedding vector as numpy array
        """
        if not text or not text.strip():
            return np.zeros(self.embedding_dimension)

        # Check cache first
        if use_cache:
            cached = embedding_cache.get_embedding(text)
            if cached is not None:
                return cached

        # Generate embedding
        if self.model is not None:
            embedding = self.model.encode(
                text,
                convert_to_numpy=True,
                show_progress_bar=False
            )
        else:
            # Fallback: use TF-IDF-like embedding
            embedding = self._fallback_embedding(text)

        # Cache the result
        if use_cache:
            embedding_cache.cache_embedding(text, embedding)

        return embedding

    def embed_batch(
        self,
        texts: List[str],
        use_cache: bool = True,
        show_progress: bool = False
    ) -> np.ndarray:
        """
        Generate embeddings for multiple texts.

        Args:
            texts: List of texts to embed
            use_cache: Whether to use cached embeddings
            show_progress: Whether to show progress bar

        Returns:
            2D numpy array of embeddings (texts x dimension)
        """
        if not texts:
            return np.array([])

        # Filter empty texts
        valid_texts = [t if t else "empty" for t in texts]

        # Check cache for each text
        embeddings_list = []
        texts_to_encode = []
        indices_to_encode = []

        if use_cache:
            for i, text in enumerate(valid_texts):
                cached = embedding_cache.get_embedding(text)
                if cached is not None:
                    embeddings_list.append((i, cached))
                else:
                    texts_to_encode.append(text)
                    indices_to_encode.append(i)
        else:
            texts_to_encode = valid_texts
            indices_to_encode = list(range(len(valid_texts)))

        # Encode remaining texts
        if texts_to_encode and self.model is not None:
            encoded = self.model.encode(
                texts_to_encode,
                convert_to_numpy=True,
                show_progress_bar=show_progress,
                batch_size=self.config.BATCH_SIZE
            )

            # Cache new embeddings
            if use_cache:
                for text, emb in zip(texts_to_encode, encoded):
                    embedding_cache.cache_embedding(text, emb)

            # Add to list in original order
            for idx, emb in zip(indices_to_encode, encoded):
                embeddings_list.append((idx, emb))

        # Sort by original index and extract arrays
        embeddings_list.sort(key=lambda x: x[0])
        result = np.array([emb for _, emb in embeddings_list])

        return result

    def embed_chunk(self, chunk) -> np.ndarray:
        """
        Generate embedding for a TextChunk object.

        Args:
            chunk: TextChunk object

        Returns:
            Embedding vector
        """
        return self.embed_text(chunk.text)

    def embed_chunks(
        self,
        chunks: List,
        use_cache: bool = True
    ) -> np.ndarray:
        """
        Generate embeddings for multiple TextChunks.

        Args:
            chunks: List of TextChunk objects
            use_cache: Whether to use cached embeddings

        Returns:
            2D numpy array of embeddings
        """
        texts = [chunk.text for chunk in chunks]
        return self.embed_batch(texts, use_cache)

    def _fallback_embedding(self, text: str) -> np.ndarray:
        """
        Fallback embedding when Sentence-BERT is not available.
        Uses simple character-based encoding.

        Args:
            text: Text to embed

        Returns:
            Embedding vector
        """
        # Simple character n-gram based embedding
        dim = self.embedding_dimension
        embedding = np.zeros(dim)

        # Use hash-based pseudo-embedding
        text_bytes = text.encode('utf-8')
        for i, byte in enumerate(text_bytes[:dim]):
            embedding[i] = byte / 255.0

        # Normalize
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm

        return embedding

    def compute_similarity(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray
    ) -> float:
        """
        Compute cosine similarity between two embeddings.

        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector

        Returns:
            Similarity score (0 to 1)
        """
        dot_product = np.dot(embedding1, embedding2)
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        similarity = dot_product / (norm1 * norm2)
        return float(similarity)

    def find_most_similar(
        self,
        query_embedding: np.ndarray,
        corpus_embeddings: np.ndarray,
        top_k: int = 5
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Find most similar embeddings to a query.

        Args:
            query_embedding: Query embedding vector
            corpus_embeddings: Corpus embedding matrix
            top_k: Number of top results to return

        Returns:
            Tuple of (indices, scores) arrays
        """
        # Compute similarities
        similarities = self.compute_similarity_batch(query_embedding, corpus_embeddings)

        # Get top-k indices
        if len(similarities) <= top_k:
            return np.arange(len(similarities)), similarities

        top_indices = np.argsort(similarities)[-top_k:][::-1]
        return top_indices, similarities[top_indices]

    def compute_similarity_batch(
        self,
        query_embedding: np.ndarray,
        corpus_embeddings: np.ndarray
    ) -> np.ndarray:
        """
        Compute similarities between query and all corpus embeddings.

        Args:
            query_embedding: Query embedding (1D)
            corpus_embeddings: Corpus embeddings (2D: n x dim)

        Returns:
            Array of similarity scores
        """
        # Normalize
        query_norm = query_embedding / (np.linalg.norm(query_embedding) + 1e-8)
        corpus_norm = corpus_embeddings / (
            np.linalg.norm(corpus_embeddings, axis=1, keepdims=True) + 1e-8
        )

        # Compute similarities
        similarities = np.dot(corpus_norm, query_norm)
        return similarities


# Global instance
embedder = Embedder()
