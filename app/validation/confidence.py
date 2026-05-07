"""
Confidence Scorer - Phase 7: Validation Layer
Calculates confidence scores for responses
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from app.utils.logger import logger
from app.config import ValidationConfig, RetrievalConfig

logger = logger


@dataclass
class ConfidenceScore:
    """Detailed confidence score breakdown."""
    overall: float
    retrieval_confidence: float
    answer_confidence: float
    source_confidence: float
    factors: Dict[str, float]
    recommendation: str  # 'accept', 'review', 'reject'

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'overall': self.overall,
            'retrieval_confidence': self.retrieval_confidence,
            'answer_confidence': self.answer_confidence,
            'source_confidence': self.source_confidence,
            'factors': self.factors,
            'recommendation': self.recommendation
        }


class ConfidenceScorer:
    """
    Calculates confidence scores for answers.

    Features:
    - Multiple factor scoring
    - Weighted combination
    - Recommendation generation
    """

    def __init__(
        self,
        validation_config: ValidationConfig = None,
        retrieval_config: RetrievalConfig = None
    ):
        """
        Initialize confidence scorer.

        Args:
            validation_config: Validation configuration
            retrieval_config: Retrieval configuration
        """
        self.validation_config = validation_config or ValidationConfig()
        self.retrieval_config = retrieval_config or RetrievalConfig()

    def score(
        self,
        answer: str,
        retrieved_chunks: List[Dict[str, Any]],
        validation_result: Dict[str, Any] = None,
        query: str = None
    ) -> ConfidenceScore:
        """
        Calculate confidence score.

        Args:
            answer: LLM answer
            retrieved_chunks: Retrieved source chunks
            validation_result: Optional validation result
            query: Original query

        Returns:
            ConfidenceScore object
        """
        factors = {}

        # Retrieval confidence (based on similarity scores)
        retrieval_confidence = self._score_retrieval(retrieved_chunks)
        factors['retrieval'] = retrieval_confidence

        # Answer confidence (based on answer characteristics)
        answer_confidence = self._score_answer(answer)
        factors['answer'] = answer_confidence

        # Source confidence (based on number and quality of sources)
        source_confidence = self._score_sources(retrieved_chunks)
        factors['source'] = source_confidence

        # Validation confidence (if validation was performed)
        validation_confidence = 0.5
        if validation_result:
            validation_confidence = validation_result.get('confidence', 0.5)
            factors['validation'] = validation_confidence

        # Weights for combining
        weights = {
            'retrieval': 0.3,
            'answer': 0.3,
            'source': 0.2,
            'validation': 0.2
        }

        # Calculate weighted overall
        overall = (
            retrieval_confidence * weights['retrieval'] +
            answer_confidence * weights['answer'] +
            source_confidence * weights['source'] +
            validation_confidence * weights['validation']
        )

        # Generate recommendation
        recommendation = self._get_recommendation(overall, validation_result)

        return ConfidenceScore(
            overall=overall,
            retrieval_confidence=retrieval_confidence,
            answer_confidence=answer_confidence,
            source_confidence=source_confidence,
            factors=factors,
            recommendation=recommendation
        )

    def _score_retrieval(self, chunks: List[Dict[str, Any]]) -> float:
        """Score based on retrieval quality."""
        if not chunks:
            return 0.0

        # Average similarity of top chunks
        similarities = [c.get('similarity', 0) for c in chunks[:3]]
        if similarities:
            avg_sim = sum(similarities) / len(similarities)
        else:
            avg_sim = 0

        # Count of good chunks
        good_chunks = sum(1 for s in similarities if s >= self.retrieval_config.HIGH_CONFIDENCE)
        chunk_factor = min(1.0, good_chunks / 2)

        return (avg_sim + chunk_factor) / 2

    def _score_answer(self, answer: str) -> float:
        """Score based on answer characteristics."""
        if not answer:
            return 0.0

        score = 0.5

        # Length factor
        length = len(answer)
        if 100 < length < 1000:
            score += 0.1
        elif length < 50:
            score -= 0.2

        # Completeness factor (has required fields)
        has_substantial_content = len(answer) > 100
        if has_substantial_content:
            score += 0.1

        # Specificity factor
        specific_indicators = ['page', 'section', 'chapter', 'figure', 'table']
        if any(ind in answer.lower() for ind in specific_indicators):
            score += 0.1

        return max(0.0, min(1.0, score))

    def _score_sources(self, chunks: List[Dict[str, Any]]) -> float:
        """Score based on source quality."""
        if not chunks:
            return 0.0

        score = 0.3

        # Number of sources
        num_chunks = len(chunks)
        if num_chunks >= 3:
            score += 0.2
        elif num_chunks >= 2:
            score += 0.1

        # Quality of sources
        max_similarity = max([c.get('similarity', 0) for c in chunks])
        if max_similarity >= 0.7:
            score += 0.3
        elif max_similarity >= 0.5:
            score += 0.2

        # Diversity (different pages)
        pages = set()
        for c in chunks:
            pages.add(c.get('page_start', 0))
            pages.add(c.get('page_end', 0))

        if len(pages) >= 3:
            score += 0.2
        elif len(pages) >= 2:
            score += 0.1

        return min(1.0, score)

    def _get_recommendation(
        self,
        overall: float,
        validation_result: Optional[Dict[str, Any]]
    ) -> str:
        """Get recommendation based on scores."""
        # Check validation issues first
        if validation_result:
            issues = validation_result.get('issues', [])
            if any('hallucination' in i.lower() for i in issues):
                return 'reject'
            if any('grounding' in i.lower() for i in issues):
                return 'review'

        # Based on overall confidence
        if overall >= 0.7:
            return 'accept'
        elif overall >= 0.4:
            return 'review'
        else:
            return 'reject'

    def adjust_for_query_type(
        self,
        score: ConfidenceScore,
        query_type: str
    ) -> ConfidenceScore:
        """
        Adjust confidence for query type.

        Args:
            score: Original confidence score
            query_type: Type of query

        Returns:
            Adjusted confidence score
        """
        adjustment = 0.0

        # Factual queries can have higher confidence
        if query_type == 'factual':
            adjustment = 0.1

        # Summary queries might have lower confidence
        elif query_type == 'summary':
            adjustment = -0.05

        # Comparison queries
        elif query_type == 'comparison':
            adjustment = 0.0  # No adjustment

        adjusted = max(0.0, min(1.0, score.overall + adjustment))

        return ConfidenceScore(
            overall=adjusted,
            retrieval_confidence=score.retrieval_confidence,
            answer_confidence=score.answer_confidence,
            source_confidence=score.source_confidence,
            factors=score.factors,
            recommendation=score.recommendation
        )


# Global instance
confidence_scorer = ConfidenceScorer()
