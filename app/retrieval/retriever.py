"""
Retriever - Phase 5: Retrieval Logic
Retrieves relevant chunks based on queries
"""

from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass

import numpy as np

from app.utils.logger import logger
from app.utils.cache import query_cache
from app.retrieval.vector_store import VectorStore
from app.processing.embedder import Embedder
from app.config import RetrievalConfig

logger = logger


@dataclass
class RetrievedChunk:
    """A chunk retrieved for a query."""
    chunk_id: str
    text: str
    page_start: int
    page_end: int
    document_id: str
    section: Optional[str]
    similarity: float
    rank: int

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'chunk_id': self.chunk_id,
            'text': self.text,
            'page_start': self.page_start,
            'page_end': self.page_end,
            'document_id': self.document_id,
            'section': self.section,
            'similarity': self.similarity,
            'rank': self.rank
        }


class Retriever:
    """
    Retrieves relevant chunks for queries.

    Features:
    - Semantic search using embeddings
    - Threshold-based filtering
    - Multiple retrieval strategies
    - Caching
    """

    def __init__(
        self,
        vector_store: VectorStore = None,
        embedder: Embedder = None,
        config: RetrievalConfig = None
    ):
        """
        Initialize retriever.

        Args:
            vector_store: Vector store instance
            embedder: Embedder instance
            config: Retrieval configuration
        """
        from app.retrieval.vector_store import vector_store as default_store
        from app.processing.embedder import embedder as default_embedder

        self.vector_store = vector_store or default_store
        self.embedder = embedder or default_embedder
        self.config = config or RetrievalConfig()

    def retrieve(
        self,
        query: str,
        top_k: int = None,
        document_id: str = None,
        use_cache: bool = True,
        return_all: bool = False
    ) -> List[RetrievedChunk]:
        """
        Retrieve relevant chunks for a query.

        Args:
            query: Query string
            top_k: Number of chunks to retrieve
            document_id: Optional filter by document
            use_cache: Whether to use query cache
            return_all: If True, return all results even if below threshold

        Returns:
            List of RetrievedChunk objects
        """
        if not query or not query.strip():
            logger.warning("Empty query received")
            return []

        top_k = top_k or self.config.TOP_K

        # Check cache first
        if use_cache and not document_id:
            cached = query_cache.get_result(query)
            if cached is not None:
                logger.debug(f"Cache hit for query: {query[:50]}...")
                return [RetrievedChunk(**c) for c in cached]

        # Generate query embedding
        query_embedding = self.embedder.embed_text(query)
        if query_embedding is None or np.all(query_embedding == 0):
            logger.error("Failed to generate query embedding")
            return []

        # Search vector store
        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k * 2,  # Get extra for filtering
            document_id=document_id,
            similarity_threshold=self.config.MIN_CHUNKS_FOR_ANSWER
        )

        # Convert to RetrievedChunk objects
        retrieved = []
        for result in results:
            # Check threshold
            if result['similarity'] < self.config.LOW_CONFIDENCE and not return_all:
                continue

            chunk = RetrievedChunk(
                chunk_id=result['chunk_id'],
                text=result['text'],
                page_start=result['page_start'],
                page_end=result['page_end'],
                document_id=result['document_id'],
                section=result.get('section'),
                similarity=float(result['similarity']),
                rank=result.get('rank', len(retrieved) + 1)
            )
            retrieved.append(chunk)

            # Check if we have enough
            if len(retrieved) >= top_k:
                break

        # Check if we have minimum required chunks
        if len(retrieved) < self.config.MIN_CHUNKS_FOR_ANSWER and not return_all:
            logger.info(
                f"Insufficient relevant chunks found: {len(retrieved)} "
                f"(required: {self.config.MIN_CHUNKS_FOR_ANSWER})"
            )
            return []

        # Cache results
        if use_cache and not document_id:
            cache_data = [c.to_dict() for c in retrieved]
            query_cache.cache_result(query, cache_data)

        logger.info(f"Retrieved {len(retrieved)} chunks for query")
        return retrieved

    def retrieve_with_filter(
        self,
        query: str,
        filter_fn: Callable[[Dict[str, Any]], bool],
        top_k: int = None
    ) -> List[RetrievedChunk]:
        """
        Retrieve with custom filter function.

        Args:
            query: Query string
            filter_fn: Function that takes chunk dict and returns bool
            top_k: Number of chunks to retrieve

        Returns:
            List of filtered RetrievedChunk objects
        """
        # Get more results than needed for filtering
        all_results = self.retrieve(query, top_k=top_k * 3, return_all=True)

        # Apply filter
        filtered = []
        for chunk in all_results:
            if filter_fn(chunk.to_dict()):
                filtered.append(chunk)
                if len(filtered) >= top_k:
                    break

        return filtered

    def retrieve_by_page(
        self,
        query: str,
        page_number: int,
        top_k: int = None
    ) -> List[RetrievedChunk]:
        """
        Retrieve chunks from a specific page.

        Args:
            query: Query string
            page_number: Page number to filter by
            top_k: Number of chunks to retrieve

        Returns:
            List of RetrievedChunk objects from specified page
        """
        return self.retrieve_with_filter(
            query,
            lambda c: c['page_start'] <= page_number <= c['page_end'],
            top_k
        )

    def retrieve_by_section(
        self,
        query: str,
        section: str,
        top_k: int = None
    ) -> List[RetrievedChunk]:
        """
        Retrieve chunks from a specific section.

        Args:
            query: Query string
            section: Section name to filter by
            top_k: Number of chunks to retrieve

        Returns:
            List of RetrievedChunk objects from specified section
        """
        return self.retrieve_with_filter(
            query,
            lambda c: c.get('section') == section,
            top_k
        )

    def get_diverse_results(
        self,
        query: str,
        max_per_doc: int = 2,
        top_k: int = None
    ) -> List[RetrievedChunk]:
        """
        Get diverse results across documents.

        Args:
            query: Query string
            max_per_doc: Maximum results per document
            top_k: Total number of results

        Returns:
            List of diverse RetrievedChunk objects
        """
        top_k = top_k or self.config.TOP_K

        # Get more results
        all_results = self.retrieve(query, top_k=top_k * 3, return_all=True)

        # Diversify across documents
        doc_counts: Dict[str, int] = {}
        diverse_results = []

        for chunk in all_results:
            doc_id = chunk.document_id

            # Check if we can add more from this doc
            if doc_counts.get(doc_id, 0) < max_per_doc:
                diverse_results.append(chunk)
                doc_counts[doc_id] = doc_counts.get(doc_id, 0) + 1

                if len(diverse_results) >= top_k:
                    break

        return diverse_results

    def get_context_for_llm(
        self,
        retrieved_chunks: List[RetrievedChunk],
        max_chunks: int = None,
        include_metadata: bool = True
    ) -> str:
        """
        Format retrieved chunks for LLM context.

        Args:
            retrieved_chunks: List of RetrievedChunk objects
            max_chunks: Maximum number of chunks to include
            include_metadata: Whether to include page/section info

        Returns:
            Formatted context string
        """
        max_chunks = max_chunks or self.config.MAX_CHUNKS_FOR_ANSWER
        chunks_to_use = retrieved_chunks[:max_chunks]

        if not chunks_to_use:
            return ""

        context_parts = []

        for i, chunk in enumerate(chunks_to_use, 1):
            part = f"[Chunk {i}]\n"

            if include_metadata:
                page_info = f"Pages: {chunk.page_range}"
                if chunk.section:
                    page_info += f" | Section: {chunk.section}"
                part += f"{page_info}\n"

            part += f"Content: {chunk.text}\n"
            part += f"Relevance: {chunk.similarity:.2f}"

            context_parts.append(part)

        return "\n\n".join(context_parts)


# Global instance
retriever = Retriever()
