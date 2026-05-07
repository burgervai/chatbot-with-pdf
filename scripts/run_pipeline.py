#!/usr/bin/env python3
"""
Run Pipeline Script - Phase 5-6
Test the QA pipeline with a query
"""

import argparse
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.pipeline import qa_pipeline
from app.retrieval.vector_store import vector_store
from app.utils.logger import logger


def main():
    parser = argparse.ArgumentParser(
        description="Test the QA pipeline with a query"
    )
    parser.add_argument(
        "--query",
        type=str,
        required=True,
        help="Question to ask"
    )
    parser.add_argument(
        "--document-id",
        type=str,
        default=None,
        help="Filter by specific document"
    )

    args = parser.parse_args()

    # Load index
    try:
        vector_store.load()
        logger.info("Loaded vector store")
    except Exception as e:
        logger.warning(f"Could not load vector store: {e}")

    # Run query
    logger.info(f"Query: {args.query}")
    result = qa_pipeline.query(args.query, args.document_id)

    # Print results
    print(f"""
=== QA Result ===

Answer: {result.answer}
Summary: {result.summary}

Key Points:
""")
    for point in result.key_points:
        print(f"  - {point}")

    print(f"""
Citations: {result.citations}
Confidence: {result.confidence:.2%}
Processing time: {result.processing_time:.2f}s
Success: {result.success}
""")


if __name__ == "__main__":
    main()
