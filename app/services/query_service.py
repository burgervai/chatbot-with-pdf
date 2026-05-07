"""
Query Service - End-to-end query handling
"""

from typing import Dict, Any, Optional
from pathlib import Path

from app.utils.logger import logger
from app.services.pipeline import qa_pipeline, QAResult
from app.config import SystemConfig

logger = logger


class QueryService:
    """
    Service for handling queries.

    Simple interface to the QA pipeline.
    """

    def __init__(self):
        """Initialize query service."""
        self.pipeline = qa_pipeline
        self.config = SystemConfig()

    def ask(
        self,
        question: str,
        document_id: str = None
    ) -> Dict[str, Any]:
        """
        Ask a question.

        Args:
            question: User question
            document_id: Optional document filter

        Returns:
            Dictionary with answer and metadata
        """
        result = self.pipeline.query(question, document_id)
        return result.to_dict()

    def check_ready(self) -> Dict[str, Any]:
        """Check if system is ready."""
        stats = self.pipeline.get_stats()
        return {
            'ready': stats['llm_configured'],
            'embeddings_loaded': stats['vector_store']['num_chunks'] > 0,
            'stats': stats
        }


# Global instance
query_service = QueryService()
