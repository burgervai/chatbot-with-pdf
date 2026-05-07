"""
Pipeline - Orchestrates the full QA pipeline
Combines all components for end-to-end processing
"""

import time
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path

from app.utils.logger import logger
from app.utils.constants import NOT_FOUND_MESSAGE
from app.config import SystemConfig, OptimizationConfig

logger = logger


@dataclass
class QAResult:
    """Result of a QA pipeline run."""
    answer: str
    summary: str
    key_points: List[str]
    citations: List[str]
    confidence: float
    sources: List[Dict[str, Any]]
    processing_time: float
    success: bool
    visualization: Optional[str] = None
    related_questions: List[str] = None
    entities: List[Dict[str, Any]] = None
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'answer': self.answer,
            'summary': self.summary,
            'key_points': self.key_points,
            'citations': self.citations,
            'confidence': self.confidence,
            'sources': self.sources,
            'visualization': self.visualization,
            'related_questions': self.related_questions or [],
            'entities': self.entities or [],
            'processing_time': self.processing_time,
            'success': self.success,
            'error_message': self.error_message
        }


class QAPipeline:
    """
    Main QA pipeline that orchestrates all components.

    Flow:
    1. Receive query
    2. Process query
    3. Retrieve relevant chunks
    4. Build prompt
    5. Generate answer
    6. Validate answer
    7. Return result
    """

    def __init__(self):
        """Initialize pipeline with all components."""
        # Import here to avoid circular imports
        from app.retrieval.vector_store import vector_store
        from app.retrieval.retriever import retriever
        from app.retrieval.query_processor import query_processor
        from app.processing.embedder import embedder
        from app.llm.gemini_client import gemini_client
        from app.llm.prompt_builder import prompt_builder
        from app.llm.response_parser import response_parser
        from app.validation.validator import validator
        from app.validation.confidence import confidence_scorer
        from app.validation.fallback import fallback_handler

        self.vector_store = vector_store
        self.retriever = retriever
        self.query_processor = query_processor
        self.embedder = embedder
        self.gemini = gemini_client
        self.prompt_builder = prompt_builder
        self.response_parser = response_parser
        self.validator = validator
        self.confidence_scorer = confidence_scorer
        self.fallback_handler = fallback_handler

        self.config = SystemConfig()
        self.optimization = OptimizationConfig()

    def query(
        self,
        question: str,
        document_id: str = None,
        top_k: int = None
    ) -> QAResult:
        """
        Process a query through the full pipeline.

        Args:
            question: User question
            document_id: Optional document filter
            top_k: Number of chunks to retrieve

        Returns:
            QAResult with answer and metadata
        """
        start_time = time.time()

        try:
            # Check if LLM is configured
            if not self.gemini.is_configured():
                if not self.gemini.configure():
                    return self._error_result(
                        "Gemini API not configured",
                        start_time
                    )

            # Process query
            processed = self.query_processor.process(question)

            # Retrieve relevant chunks
            chunks = self.retriever.retrieve(
                query=processed.cleaned,
                top_k=top_k or self.optimization.MAX_CHUNKS_TO_LLM,
                document_id=document_id
            )

            if not chunks:
                logger.info("No relevant chunks found")
                fallback = self.fallback_handler.handle_not_found(question)
                return self._fallback_result(fallback, start_time)

            # Build prompt
            system_prompt, query_prompt = self.prompt_builder.build_qa_prompt(
                chunks=[c.to_dict() for c in chunks],
                question=question,
                max_chunks=self.optimization.MAX_CHUNKS_TO_LLM
            )

            # Generate answer
            response = self.gemini.generate_with_retry(query_prompt, system_prompt)

            if not response:
                return self._error_result("Failed to generate response", start_time)

            # Parse response
            parsed = self.response_parser.parse(response)

            if not parsed.is_valid:
                fallback = self.fallback_handler.handle_low_confidence(
                    parsed.answer,
                    [c.to_dict() for c in chunks],
                    ["Response validation failed"]
                )
                return self._fallback_result(fallback, start_time)

            # Validate
            validation = self.validator.validate(
                parsed.answer,
                [c.to_dict() for c in chunks],
                parsed.citations
            )

            # Calculate confidence
            confidence = self.confidence_scorer.score(
                answer=parsed.answer,
                retrieved_chunks=[c.to_dict() for c in chunks],
                validation_result=validation.to_dict(),
                query=question
            )

            # Check if we should reject based on validation
            if confidence.recommendation == 'reject':
                fallback = self.fallback_handler.handle_validation_failure(
                    validation.issues,
                    [c.to_dict() for c in chunks]
                )
                return self._fallback_result(fallback, start_time)

            # Success!
            processing_time = time.time() - start_time

            return QAResult(
                answer=parsed.answer,
                summary=parsed.summary,
                key_points=parsed.key_points,
                citations=parsed.citations,
                confidence=confidence.overall,
                sources=[c.to_dict() for c in chunks[:3]],
                visualization=parsed.visualization,
                related_questions=parsed.related_questions,
                entities=parsed.entities,
                processing_time=processing_time,
                success=True
            )

        except Exception as e:
            logger.error(f"Pipeline error: {e}")
            return self._error_result(str(e), start_time)

    def _error_result(self, error: str, start_time: float) -> QAResult:
        """Create error result."""
        fallback = self.fallback_handler.handle_error(error, "")
        return QAResult(
            answer=fallback.answer,
            summary=fallback.summary,
            key_points=fallback.key_points,
            citations=fallback.citations,
            confidence=0.0,
            sources=[],
            processing_time=time.time() - start_time,
            success=False,
            error_message=error
        )

    def _fallback_result(self, fallback, start_time: float) -> QAResult:
        """Create fallback result."""
        return QAResult(
            answer=fallback.answer,
            summary=fallback.summary,
            key_points=fallback.key_points,
            citations=fallback.citations,
            confidence=fallback.confidence,
            sources=[],
            processing_time=time.time() - start_time,
            success=True
        )

    def get_stats(self) -> Dict[str, Any]:
        """Get pipeline statistics."""
        return {
            'vector_store': self.vector_store.get_stats(),
            'llm_configured': self.gemini.is_configured(),
            'embedder_available': self.embedder.is_available()
        }


# Global instance
qa_pipeline = QAPipeline()
