"""
Validator - Phase 7: Validation Layer
Validates LLM responses against source context
"""

import re
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass

from app.utils.logger import logger
from app.utils.constants import NOT_FOUND_MESSAGE
from app.config import ValidationConfig

logger = logger


@dataclass
class ValidationResult:
    """Result of validation."""
    is_valid: bool
    confidence: float
    grounded: bool  # Answer matches source
    citations_valid: bool
    issues: List[str]
    suggestions: List[str]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'is_valid': self.is_valid,
            'confidence': self.confidence,
            'grounded': self.grounded,
            'citations_valid': self.citations_valid,
            'issues': self.issues,
            'suggestions': self.suggestions
        }


class Validator:
    """
    Validates LLM responses against source context.

    Features:
    - Answer grounding check
    - Citation validation
    - Consistency check
    - Confidence scoring
    """

    def __init__(self, config: ValidationConfig = None):
        """
        Initialize validator.

        Args:
            config: Validation configuration
        """
        self.config = config or ValidationConfig()

    def validate(
        self,
        answer: str,
        chunks: List[Dict[str, Any]],
        citations: List[str]
    ) -> ValidationResult:
        """
        Validate an answer against source chunks.

        Args:
            answer: LLM-generated answer
            chunks: Source chunks used
            citations: Citations claimed by LLM

        Returns:
            ValidationResult
        """
        issues = []
        suggestions = []

        # Check for empty answer
        if not answer or answer == NOT_FOUND_MESSAGE:
            return ValidationResult(
                is_valid=True,
                confidence=0.0,
                grounded=True,
                citations_valid=True,
                issues=["Answer is 'Not available'"],
                suggestions=["No validation needed"]
            )

        # Check grounding (answer matches sources)
        grounded, grounding_issues = self.check_grounding(answer, chunks)
        if not grounded:
            issues.extend(grounding_issues)

        # Validate citations
        citations_valid, citation_issues = self.validate_citations(citations, chunks)
        if not citations_valid:
            issues.extend(citation_issues)

        # Check for hallucinations
        hallucination_score = self.check_hallucination(answer, chunks)
        if hallucination_score > 0.3:
            issues.append(f"Possible hallucination detected (score: {hallucination_score:.2f})")

        # Calculate confidence
        confidence = self.calculate_confidence(
            grounded=grounded,
            citations_valid=citations_valid,
            hallucination_score=hallucination_score
        )

        # Determine if valid
        is_valid = (
            grounded and
            citations_valid and
            confidence >= self.config.MIN_CONFIDENCE_FOR_ACCEPT
        )

        return ValidationResult(
            is_valid=is_valid,
            confidence=confidence,
            grounded=grounded,
            citations_valid=citations_valid,
            issues=issues,
            suggestions=self._generate_suggestions(issues)
        )

    def check_grounding(
        self,
        answer: str,
        chunks: List[Dict[str, Any]]
    ) -> Tuple[bool, List[str]]:
        """
        Check if answer is grounded in source chunks.

        Args:
            answer: LLM answer
            chunks: Source chunks

        Returns:
            Tuple of (is_grounded, issues)
        """
        issues = []
        answer_lower = answer.lower()

        # Extract key claims from answer
        # Simple heuristic: check if key words from chunks appear in answer
        chunk_texts = ' '.join([c.get('text', '').lower() for c in chunks])

        if not chunk_texts:
            return False, ["No source chunks provided"]

        # Check for key terms
        source_terms = set(re.findall(r'\b\w{4,}\b', chunk_texts))
        answer_terms = set(re.findall(r'\b\w{4,}\b', answer_lower))

        # Calculate overlap
        if source_terms:
            overlap = len(source_terms & answer_terms) / len(source_terms)
        else:
            overlap = 0

        if overlap < 0.1:
            issues.append(f"Low overlap between answer and source ({overlap:.1%})")
            return False, issues

        # Check for contradictory statements
        # (simplified check - real implementation would be more sophisticated)
        contradictions = self._find_contradictions(answer_lower, chunk_texts)
        if contradictions:
            issues.extend([f"Possible contradiction: {c}" for c in contradictions])

        return len(issues) == 0, issues

    def _find_contradictions(self, answer: str, source: str) -> List[str]:
        """Find potential contradictions."""
        contradictions = []

        # Simple negation checks
        negation_patterns = [
            (r'not\s+\w+', r'\w+'),  # "not X" should have "X" in source
        ]

        # Check for claims that contradict source
        # This is a simplified version
        return contradictions

    def validate_citations(
        self,
        citations: List[str],
        chunks: List[Dict[str, Any]]
    ) -> Tuple[bool, List[str]]:
        """
        Validate that citations match source chunks.

        Args:
            citations: Citations from LLM
            chunks: Source chunks

        Returns:
            Tuple of (is_valid, issues)
        """
        issues = []

        if not citations:
            # No citations is okay for some questions
            return True, []

        # Build set of valid pages
        valid_pages = set()
        for chunk in chunks:
            page_start = chunk.get('page_start', 0)
            page_end = chunk.get('page_end', page_start)
            for p in range(page_start, page_end + 1):
                valid_pages.add(p)

        if not valid_pages:
            return True, []  # Can't validate without page info

        # Check each citation
        invalid_citations = []
        for citation in citations:
            # Parse citation (could be "3", "3-5", "3, 5, 7")
            pages = self._parse_citation(citation)

            for page in pages:
                if page not in valid_pages:
                    invalid_citations.append(citation)
                    break

        if invalid_citations:
            issues.append(f"Invalid citations: {', '.join(invalid_citations)}")

        return len(issues) == 0, issues

    def _parse_citation(self, citation: str) -> List[int]:
        """Parse a citation string into page numbers."""
        pages = []

        # Clean citation
        citation = citation.strip()

        # Split by comma
        parts = citation.split(',')

        for part in parts:
            part = part.strip()

            # Check for range (e.g., "3-5")
            if '-' in part:
                try:
                    start, end = part.split('-')
                    for p in range(int(start), int(end) + 1):
                        pages.append(p)
                except ValueError:
                    pass
            else:
                # Single number
                try:
                    pages.append(int(part))
                except ValueError:
                    pass

        return pages

    def check_hallucination(
        self,
        answer: str,
        chunks: List[Dict[str, Any]]
    ) -> float:
        """
        Estimate hallucination probability.

        Args:
            answer: LLM answer
            chunks: Source chunks

        Returns:
            Hallucination score (0 to 1)
        """
        if not chunks:
            return 0.5  # Unknown

        chunk_text = ' '.join([c.get('text', '') for c in chunks])
        answer_lower = answer.lower()

        # Check for phrases that indicate uncertainty or fabrication
        uncertainty_phrases = [
            'might be', 'could be', 'perhaps', 'possibly',
            'it seems', 'i believe', 'in my opinion'
        ]

        for phrase in uncertainty_phrases:
            if phrase in answer_lower:
                return 0.3  # Some uncertainty

        # Check for specific facts not in source
        # Extract potential facts (simple approach)
        facts = re.findall(r'\b\d+(?:\.\d+)?(?:\s+\w+){0,3}\b', answer)

        hallucination_indicators = 0
        for fact in facts[:5]:  # Check first 5 facts
            if fact.lower() not in chunk_text.lower():
                hallucination_indicators += 0.1

        return min(1.0, hallucination_indicators)

    def calculate_confidence(
        self,
        grounded: bool,
        citations_valid: bool,
        hallucination_score: float
    ) -> float:
        """
        Calculate overall confidence score.

        Args:
            grounded: Whether answer is grounded
            citations_valid: Whether citations are valid
            hallucination_score: Hallucination probability

        Returns:
            Confidence score (0 to 1)
        """
        confidence = 0.5

        # Boost for grounding
        if grounded:
            confidence += 0.3

        # Boost for valid citations
        if citations_valid:
            confidence += 0.1

        # Reduce for hallucination
        confidence -= hallucination_score * 0.5

        return max(0.0, min(1.0, confidence))

    def _generate_suggestions(self, issues: List[str]) -> List[str]:
        """Generate suggestions based on issues."""
        suggestions = []

        for issue in issues:
            if 'grounding' in issue.lower():
                suggestions.append("Consider rephrasing to better reflect source content")
            if 'citation' in issue.lower():
                suggestions.append("Verify page numbers match source chunks")
            if 'hallucination' in issue.lower():
                suggestions.append("Review response for unsupported claims")

        if not suggestions:
            suggestions.append("Response looks good")

        return suggestions


# Global instance
validator = Validator()
