"""
Test Validation Module - Phase 11
Tests for the validation layer
"""

import pytest
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.validation.validator import Validator, ValidationResult
from app.validation.confidence import ConfidenceScorer, ConfidenceScore
from app.validation.fallback import FallbackHandler, FallbackResponse


class TestValidator:
    """Tests for Validator."""

    def test_validator_initialization(self):
        """Test validator initialization."""
        validator = Validator()
        assert validator is not None

    def test_validate_not_found(self):
        """Test validation of 'not found' response."""
        validator = Validator()

        result = validator.validate(
            answer="Not available in document",
            chunks=[],
            citations=[]
        )

        assert result.is_valid == True
        assert result.confidence == 0.0

    def test_validate_with_chunks(self):
        """Test validation with source chunks."""
        validator = Validator()

        chunks = [
            {
                'chunk_id': 'chunk_1',
                'text': 'Python is a programming language.',
                'page_start': 1,
                'page_end': 1
            }
        ]

        result = validator.validate(
            answer="Python is a programming language.",
            chunks=chunks,
            citations=["1"]
        )

        assert result.is_valid == True
        assert result.confidence > 0.0

    def test_citation_validation(self):
        """Test citation validation."""
        validator = Validator()

        chunks = [
            {'page_start': 1, 'page_end': 3},
            {'page_start': 5, 'page_end': 7}
        ]

        # Valid citations
        valid, issues = validator.validate_citations(["1", "6"], chunks)
        assert valid == True

        # Invalid citation
        valid, issues = validator.validate_citations(["10"], chunks)
        assert valid == False


class TestConfidenceScorer:
    """Tests for ConfidenceScorer."""

    def test_scorer_initialization(self):
        """Test scorer initialization."""
        scorer = ConfidenceScorer()
        assert scorer is not None

    def test_score_with_results(self):
        """Test scoring with retrieval results."""
        scorer = ConfidenceScorer()

        chunks = [
            {'similarity': 0.9, 'text': 'Content', 'page_start': 1, 'page_end': 1},
            {'similarity': 0.8, 'text': 'More', 'page_start': 2, 'page_end': 2}
        ]

        score = scorer.score(
            answer="Test answer about the content",
            retrieved_chunks=chunks
        )

        assert score.overall >= 0.0
        assert score.overall <= 1.0
        assert score.retrieval_confidence >= 0.0
        assert score.answer_confidence >= 0.0

    def test_empty_chunks_score(self):
        """Test scoring with no chunks."""
        scorer = ConfidenceScorer()

        score = scorer.score(
            answer="Some answer",
            retrieved_chunks=[]
        )

        assert score.overall >= 0.0
        assert score.source_confidence == 0.0


class TestFallbackHandler:
    """Tests for FallbackHandler."""

    def test_handler_initialization(self):
        """Test handler initialization."""
        handler = FallbackHandler()
        assert handler is not None

    def test_handle_not_found(self):
        """Test handling not found response."""
        handler = FallbackHandler()

        result = handler.handle_not_found("What is quantum computing?")

        assert result.answer == "Not available in document"
        assert result.confidence == 0.0
        assert result.fallback_reason == "Information not found in document"
        assert len(result.suggestions) > 0

    def test_handle_error(self):
        """Test handling error response."""
        handler = FallbackHandler()

        result = handler.handle_error("API timeout", "test query")

        assert result.confidence == 0.0
        assert result.fallback_reason == "Error: API timeout"

    def test_generate_recovery_suggestions(self):
        """Test generating recovery suggestions."""
        handler = FallbackHandler()

        suggestions = handler.generate_recovery_suggestions(
            query="test",
            chunks=[{'similarity': 0.2}],
            confidence_score=0.2
        )

        assert len(suggestions) > 0
        assert len(suggestions) <= 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
