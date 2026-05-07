"""
Test Pipeline Module - Phase 11
Tests for the QA pipeline
"""

import pytest
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.pipeline import QAPipeline, QAResult
from app.services.ingestion_service import IngestionService, IngestionResult


class TestQAPipeline:
    """Tests for QA Pipeline."""

    def test_pipeline_initialization(self):
        """Test pipeline initialization."""
        pipeline = QAPipeline()
        assert pipeline is not None
        assert pipeline.retriever is not None
        assert pipeline.query_processor is not None

    def test_pipeline_stats(self):
        """Test getting pipeline statistics."""
        pipeline = QAPipeline()
        stats = pipeline.get_stats()

        assert 'vector_store' in stats
        assert 'llm_configured' in stats
        assert 'embedder_available' in stats


class TestIngestionService:
    """Tests for Ingestion Service."""

    def test_service_initialization(self):
        """Test service initialization."""
        service = IngestionService()
        assert service is not None
        assert service.pdf_loader is not None
        assert service.pdf_parser is not None
        assert service.text_cleaner is not None


class TestQAResult:
    """Tests for QA Result dataclass."""

    def test_result_to_dict(self):
        """Test converting result to dictionary."""
        result = QAResult(
            answer="Test answer",
            summary="Test summary",
            key_points=["Point 1", "Point 2"],
            citations=["p.1", "p.2"],
            confidence=0.85,
            sources=[{"chunk_id": "c1", "text": "source text"}],
            processing_time=1.5,
            success=True
        )

        result_dict = result.to_dict()

        assert result_dict['answer'] == "Test answer"
        assert result_dict['summary'] == "Test summary"
        assert result_dict['confidence'] == 0.85
        assert result_dict['success'] == True


class TestIngestionResult:
    """Tests for Ingestion Result dataclass."""

    def test_result_to_dict(self):
        """Test converting result to dictionary."""
        result = IngestionResult(
            document_id="test-123",
            document_title="Test Document",
            num_pages=10,
            num_chunks=25,
            num_embeddings=25,
            status="completed",
            processing_time=5.2,
            errors=[]
        )

        result_dict = result.to_dict()

        assert result_dict['document_id'] == "test-123"
        assert result_dict['num_pages'] == 10
        assert result_dict['status'] == "completed"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
