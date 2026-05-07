"""
Test Retrieval Module - Phase 11
Tests for the retrieval system
"""

import pytest
import numpy as np
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.retrieval.vector_store import VectorStore
from app.retrieval.retriever import Retriever, RetrievedChunk
from app.retrieval.filter import ResultFilter
from app.retrieval.query_processor import QueryProcessor


class TestVectorStore:
    """Tests for VectorStore."""

    def test_create_index(self):
        """Test index creation."""
        store = VectorStore()
        store.create_index(dimension=384)
        assert store.embedding_dimension == 384

    def test_add_embeddings(self):
        """Test adding embeddings."""
        store = VectorStore()
        store.create_index(dimension=128)

        embeddings = np.random.rand(5, 128).astype('float32')
        chunks = [
            {'chunk_id': f'chunk_{i}', 'text': f'Text {i}', 'page_start': i}
            for i in range(5)
        ]

        store.add_embeddings(embeddings, chunks, document_id='test_doc')

        assert len(store.chunks) == 5
        assert 'test_doc' in store.document_ids

    def test_search(self):
        """Test similarity search."""
        store = VectorStore()
        store.create_index(dimension=128)

        # Add some embeddings
        embeddings = np.random.rand(5, 128).astype('float32')
        chunks = [
            {'chunk_id': f'chunk_{i}', 'text': f'Content about topic {i}', 'page_start': i}
            for i in range(5)
        ]

        store.add_embeddings(embeddings, chunks)

        # Search
        query = np.random.rand(128).astype('float32')
        results = store.search(query, top_k=3)

        assert len(results) <= 3
        for r in results:
            assert 'similarity' in r


class TestRetriever:
    """Tests for Retriever."""

    def test_retrieve_empty_query(self):
        """Test empty query handling."""
        retriever = Retriever()

        result = retriever.retrieve("")
        assert result == []

    def test_retrieve_with_empty_store(self):
        """Test retrieval with no data."""
        retriever = Retriever()

        result = retriever.retrieve("test query")
        assert result == []


class TestResultFilter:
    """Tests for ResultFilter."""

    def test_threshold_filter(self):
        """Test threshold filtering."""
        filter = ResultFilter()

        results = [
            {'similarity': 0.9, 'text': 'High'},
            {'similarity': 0.5, 'text': 'Medium'},
            {'similarity': 0.2, 'text': 'Low'},
        ]

        filtered = filter.filter_by_threshold(results, threshold=0.4)
        assert len(filtered) == 2
        assert all(r['similarity'] >= 0.4 for r in filtered)

    def test_page_range_filter(self):
        """Test page range filtering."""
        filter = ResultFilter()

        results = [
            {'page_start': 1, 'page_end': 1, 'text': 'Page 1'},
            {'page_start': 5, 'page_end': 10, 'text': 'Pages 5-10'},
            {'page_start': 15, 'page_end': 20, 'text': 'Pages 15-20'},
        ]

        filtered = filter.filter_by_page_range(results, min_page=5, max_page=12)
        assert len(filtered) == 1
        assert filtered[0]['page_start'] == 5


class TestQueryProcessor:
    """Tests for QueryProcessor."""

    def test_clean_query(self):
        """Test query cleaning."""
        processor = QueryProcessor()

        dirty = "  What   is  AI???  "
        cleaned = processor.clean(dirty)

        assert cleaned == "What is AI?"

    def test_detect_query_type(self):
        """Test query type detection."""
        processor = QueryProcessor()

        assert processor.detect_type("What is Python?") == 'definition'
        assert processor.detect_type("Who invented AI?") == 'factual'
        assert processor.detect_type("Compare Python and Java") == 'comparison'
        assert processor.detect_type("Summarize this document") == 'summary'

    def test_extract_keywords(self):
        """Test keyword extraction."""
        processor = QueryProcessor()

        keywords = processor.extract_keywords("What is machine learning?")
        assert 'machine' in keywords
        assert 'learning' in keywords
        assert 'what' not in keywords  # stop word


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
