"""
PDF Parser - Phase 1: PDF Ingestion
Extracts text and metadata from PDF files using PyMuPDF
"""

from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

import fitz  # PyMuPDF

from app.utils.logger import logger
from app.config import IngestionConfig

logger = logger


@dataclass
class ExtractedPage:
    """Represents extracted content from a PDF page."""
    page_number: int
    text: str
    is_scanned: bool
    images_count: int
    metadata: Dict[str, Any]


@dataclass
class ExtractionResult:
    """Result of PDF extraction."""
    document_id: str
    pages: List[ExtractedPage]
    total_pages: int
    total_text_length: int
    has_scanned_pages: bool
    metadata: Dict[str, Any]


class PDFParser:
    """
    Parses PDF files and extracts text content.

    Features:
    - Text extraction with page tracking
    - Scanned page detection
    - Image counting
    - Metadata extraction
    """

    def __init__(self, config: IngestionConfig = None):
        """
        Initialize PDF parser.

        Args:
            config: Ingestion configuration
        """
        self.config = config or IngestionConfig()

    def parse(self, file_path: Path, document_id: str) -> ExtractionResult:
        """
        Parse a PDF file and extract all content.

        Args:
            file_path: Path to PDF file
            document_id: Unique document identifier

        Returns:
            ExtractionResult with all extracted content
        """
        logger.info(f"Parsing PDF: {file_path}")

        doc = fitz.open(str(file_path))
        pages: List[ExtractedPage] = []
        total_text_length = 0
        has_scanned = False

        # Extract document metadata
        metadata = self._extract_document_metadata(doc)

        for page_num in range(len(doc)):
            page = doc[page_num]

            # Extract text
            text = page.get_text("text")

            # Check if page might be scanned (very little text)
            is_scanned = len(text.strip()) < 50 and page.get_images()

            if is_scanned:
                has_scanned = True
                logger.info(f"Page {page_num + 1} appears to be scanned")

            # Count images
            images_count = len(page.get_images())

            # Get page metadata
            page_metadata = {
                "width": page.rect.width,
                "height": page.rect.height,
                "rotation": page.rotation,
            }

            extracted_page = ExtractedPage(
                page_number=page_num + 1,  # 1-indexed
                text=text,
                is_scanned=is_scanned,
                images_count=images_count,
                metadata=page_metadata
            )

            pages.append(extracted_page)
            total_text_length += len(text)

        doc.close()

        logger.info(f"Extracted {len(pages)} pages, {total_text_length} characters")

        return ExtractionResult(
            document_id=document_id,
            pages=pages,
            total_pages=len(pages),
            total_text_length=total_text_length,
            has_scanned_pages=has_scanned,
            metadata=metadata
        )

    def parse_page(self, file_path: Path, page_number: int) -> ExtractedPage:
        """
        Parse a single page from PDF.

        Args:
            file_path: Path to PDF file
            page_number: Page number (1-indexed)

        Returns:
            ExtractedPage object
        """
        doc = fitz.open(str(file_path))

        if page_number < 1 or page_number > len(doc):
            raise ValueError(f"Invalid page number: {page_number}")

        page = doc[page_number - 1]
        text = page.get_text("text")
        is_scanned = len(text.strip()) < 50 and page.get_images()
        images_count = len(page.get_images())

        page_metadata = {
            "width": page.rect.width,
            "height": page.rect.height,
            "rotation": page.rotation,
        }

        doc.close()

        return ExtractedPage(
            page_number=page_number,
            text=text,
            is_scanned=is_scanned,
            images_count=images_count,
            metadata=page_metadata
        )

    def _extract_document_metadata(self, doc: fitz.Document) -> Dict[str, Any]:
        """
        Extract metadata from PDF document.

        Args:
            doc: PyMuPDF document object

        Returns:
            Dictionary of metadata
        """
        raw_metadata = doc.metadata

        return {
            "title": raw_metadata.get("title", ""),
            "author": raw_metadata.get("author", ""),
            "subject": raw_metadata.get("subject", ""),
            "creator": raw_metadata.get("creator", ""),
            "producer": raw_metadata.get("producer", ""),
            "creation_date": raw_metadata.get("creationDate", ""),
            "modification_date": raw_metadata.get("modDate", ""),
        }

    def detect_scanned_pages(self, file_path: Path) -> List[int]:
        """
        Detect which pages are likely scanned.

        Args:
            file_path: Path to PDF file

        Returns:
            List of page numbers that appear to be scanned
        """
        doc = fitz.open(str(file_path))
        scanned_pages = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")

            # Scanned if very little text and has images
            if len(text.strip()) < 50 and page.get_images():
                scanned_pages.append(page_num + 1)

        doc.close()
        return scanned_pages


# Global instance
pdf_parser = PDFParser()
