"""
Fallback Handler - Phase 7: Validation Layer
Handles responses when validation fails or content is not found
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from app.utils.logger import logger
from app.utils.constants import NOT_FOUND_MESSAGE
from app.config import ValidationConfig

logger = logger


@dataclass
class FallbackResponse:
    """A fallback response when normal processing fails."""
    answer: str
    summary: str
    key_points: List[str]
    citations: List[str]
    confidence: float
    fallback_reason: str
    suggestions: List[str]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'answer': self.answer,
            'summary': self.summary,
            'key_points': self.key_points,
            'citations': self.citations,
            'confidence': self.confidence,
            'fallback_reason': self.fallback_reason,
            'suggestions': self.suggestions
        }


class FallbackHandler:
    """
    Handles fallback responses.

    Features:
    - Not found handling
    - Partial answer generation
    - Error recovery
    - User-friendly messages
    """

    def __init__(self, config: ValidationConfig = None):
        """
        Initialize fallback handler.

        Args:
            config: Validation configuration
        """
        self.config = config or ValidationConfig()

    def handle_not_found(
        self,
        query: str,
        suggestions: List[str] = None
    ) -> FallbackResponse:
        """
        Handle case where answer is not found in document.

        Args:
            query: Original query
            suggestions: Optional suggestions for user

        Returns:
            FallbackResponse
        """
        suggestions = suggestions or []

        # Add default suggestions
        if not suggestions:
            suggestions = [
                "Try rephrasing your question",
                "Ask about specific terms or concepts",
                "Check if the document contains this information"
            ]

        return FallbackResponse(
            answer=NOT_FOUND_MESSAGE,
            summary="The requested information was not found in the document.",
            key_points=[
                "The query topic may not be covered in this document",
                "Consider searching for related terms",
                "The document may not contain this specific information"
            ],
            citations=[],
            confidence=0.0,
            fallback_reason="Information not found in document",
            suggestions=suggestions
        )

    def handle_low_confidence(
        self,
        partial_answer: str,
        chunks: List[Dict[str, Any]],
        reasons: List[str]
    ) -> FallbackResponse:
        """
        Handle case where confidence is low.

        Args:
            partial_answer: Partial or uncertain answer
            chunks: Source chunks that were retrieved
            reasons: List of low confidence reasons

        Returns:
            FallbackResponse with caveats
        """
        suggestions = []

        for reason in reasons:
            if 'similarity' in reason.lower():
                suggestions.append("Try a more specific query")
            if 'grounding' in reason.lower():
                suggestions.append("The answer may not be accurate")
            if 'citation' in reason.lower():
                suggestions.append("Verify information from primary sources")

        # Format citations from chunks
        citations = []
        if chunks:
            for chunk in chunks[:2]:
                page = chunk.get('page_start', 0)
                if page:
                    citations.append(f"p.{page}")

        return FallbackResponse(
            answer=partial_answer,
            summary="The answer has limited confidence. Please verify.",
            key_points=[
                "This information may be partially accurate",
                "Consider checking additional sources",
                "The answer is based on limited context"
            ],
            citations=citations,
            confidence=0.3,
            fallback_reason="Low confidence in answer",
            suggestions=suggestions
        )

    def handle_validation_failure(
        self,
        issues: List[str],
        chunks: List[Dict[str, Any]]
    ) -> FallbackResponse:
        """
        Handle case where validation failed.

        Args:
            issues: List of validation issues
            chunks: Source chunks

        Returns:
            FallbackResponse
        """
        # Identify main issue
        grounding_failed = any('ground' in i.lower() for i in issues)
        hallucination_detected = any('hallucination' in i.lower() for i in issues)
        citation_invalid = any('citation' in i.lower() for i in issues)

        suggestions = []

        if grounding_failed:
            suggestions.append("The response may not accurately reflect the source")
        if hallucination_detected:
            suggestions.append("Some claims may not be supported by the source")
        if citation_invalid:
            suggestions.append("Page citations do not match source chunks")

        # Get basic citations from chunks
        citations = []
        if chunks:
            for chunk in chunks[:3]:
                page_start = chunk.get('page_start', 0)
                page_end = chunk.get('page_end', page_start)
                if page_start == page_end:
                    citations.append(f"p.{page_start}")
                else:
                    citations.append(f"pp.{page_start}-{page_end}")

        return FallbackResponse(
            answer="The response could not be fully validated.",
            summary="There may be issues with the accuracy of this response.",
            key_points=[
                "Response validation raised concerns",
                "Information should be verified from source",
                "Consider rephrasing the query"
            ],
            citations=citations,
            confidence=0.2,
            fallback_reason="Validation failed",
            suggestions=suggestions
        )

    def handle_partial_answer(
        self,
        partial: str,
        missing_aspects: List[str],
        chunks: List[Dict[str, Any]]
    ) -> FallbackResponse:
        """
        Handle case where only partial answer is available.

        Args:
            partial: Partial answer text
            missing_aspects: What aspects could not be answered
            chunks: Source chunks

        Returns:
            FallbackResponse
        """
        citations = []
        if chunks:
            for chunk in chunks[:2]:
                page = chunk.get('page_start', 0)
                if page:
                    citations.append(f"p.{page}")

        return FallbackResponse(
            answer=partial,
            summary="Only partial information was found.",
            key_points=[
                f"Could not fully address: {', '.join(missing_aspects[:2])}",
                "Try asking about specific aspects separately",
                "More detailed information may be in the document"
            ],
            citations=citations,
            confidence=0.4,
            fallback_reason="Partial information only",
            suggestions=[
                "Break down complex questions into simpler ones",
                "Focus on specific aspects of your query",
                "Check different sections of the document"
            ]
        )

    def handle_error(
        self,
        error_message: str,
        query: str
    ) -> FallbackResponse:
        """
        Handle case where an error occurred.

        Args:
            error_message: Error description
            query: Original query

        Returns:
            FallbackResponse
        """
        logger.error(f"Error in QA pipeline: {error_message}")

        return FallbackResponse(
            answer="An error occurred while processing your query.",
            summary="Unable to generate a response at this time.",
            key_points=[
                "An error was encountered during processing",
                "The system may need to be restarted",
                "Please try again later"
            ],
            citations=[],
            confidence=0.0,
            fallback_reason=f"Error: {error_message}",
            suggestions=[
                "Try again in a few moments",
                "Simplify your query",
                "Check if the system is operational"
            ]
        )

    def generate_recovery_suggestions(
        self,
        query: str,
        chunks: List[Dict[str, Any]],
        confidence_score: float
    ) -> List[str]:
        """
        Generate suggestions for improving results.

        Args:
            query: Original query
            chunks: Retrieved chunks
            confidence_score: Current confidence

        Returns:
            List of suggestions
        """
        suggestions = []

        # Based on number of chunks
        if len(chunks) < 2:
            suggestions.append("Try a more general query to get more results")

        # Based on confidence
        if confidence_score < 0.3:
            suggestions.append("The query may not match document content")
            suggestions.append("Try different keywords or phrasing")

        # Based on query characteristics
        if len(query.split()) < 3:
            suggestions.append("Add more context to your query")

        if '?' not in query:
            suggestions.append("Try forming your query as a question")

        # Default suggestions
        if not suggestions:
            suggestions = [
                "Try rephrasing the question",
                "Ask about specific sections",
                "Check spelling and terminology"
            ]

        return suggestions[:3]  # Limit to 3 suggestions


# Global instance
fallback_handler = FallbackHandler()
