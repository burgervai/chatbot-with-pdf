#!/usr/bin/env python3
"""
Ingestion Script - Phase 1
One-time script to ingest PDFs into the vector database
"""

import argparse
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.ingestion_service import ingestion_service
from app.utils.logger import logger


def main():
    parser = argparse.ArgumentParser(
        description="Ingest a PDF into the vector database"
    )
    parser.add_argument(
        "pdf_path",
        type=str,
        help="Path to the PDF file"
    )
    parser.add_argument(
        "--title",
        type=str,
        default=None,
        help="Document title (defaults to filename)"
    )
    parser.add_argument(
        "--skip-ocr",
        action="store_true",
        help="Skip OCR even for scanned pages"
    )

    args = parser.parse_args()

    pdf_path = Path(args.pdf_path)

    if not pdf_path.exists():
        logger.error(f"PDF file not found: {pdf_path}")
        sys.exit(1)

    if not pdf_path.suffix.lower() == '.pdf':
        logger.error("File must be a PDF")
        sys.exit(1)

    logger.info(f"Ingesting PDF: {pdf_path}")

    result = ingestion_service.ingest_pdf(
        pdf_path,
        title=args.title,
        skip_ocr=args.skip_ocr
    )

    if result.status == 'completed':
        logger.info(f"""
Ingestion completed successfully!

Document ID: {result.document_id}
Title: {result.document_title}
Pages: {result.num_pages}
Chunks: {result.num_chunks}
Embeddings: {result.num_embeddings}
Processing time: {result.processing_time:.2f}s
""")
    else:
        logger.error(f"Ingestion failed: {result.errors}")
        sys.exit(1)


if __name__ == "__main__":
    main()
