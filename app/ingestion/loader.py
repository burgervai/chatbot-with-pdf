"""
PDF Loader - Phase 1: PDF Ingestion
Loads PDF files from various sources
"""

import os
import uuid
from pathlib import Path
from typing import Optional, Union
from dataclasses import dataclass

from app.utils.logger import logger
from app.config import RAW_DIR, APIConfig

logger = logger


@dataclass
class PDFDocument:
    """Represents a loaded PDF document."""
    file_path: Path
    file_id: str
    file_name: str
    file_size: int
    num_pages: int
    status: str = "loaded"


class PDFLoader:
    """
    Handles loading PDF files from various sources.

    Supports:
    - Local file path
    - Uploaded file bytes
    - URL download
    """

    def __init__(self, storage_dir: Path = None):
        """
        Initialize PDF loader.

        Args:
            storage_dir: Directory to store uploaded PDFs
        """
        self.storage_dir = storage_dir or RAW_DIR
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def load_from_path(self, file_path: Union[str, Path]) -> PDFDocument:
        """
        Load PDF from local file path.

        Args:
            file_path: Path to PDF file

        Returns:
            PDFDocument object

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file is not a valid PDF
        """
        file_path = Path(file_path)

        if not file_path.exists():
            logger.error(f"PDF file not found: {file_path}")
            raise FileNotFoundError(f"PDF file not found: {file_path}")

        if file_path.suffix.lower() != '.pdf':
            logger.error(f"File is not a PDF: {file_path}")
            raise ValueError(f"File must be a PDF, got: {file_path.suffix}")

        # Check file size
        file_size = file_path.stat().st_size
        max_size = APIConfig.MAX_FILE_SIZE_MB * 1024 * 1024
        if file_size > max_size:
            logger.error(f"File too large: {file_size} bytes (max: {max_size})")
            raise ValueError(f"File too large. Maximum size: {APIConfig.MAX_FILE_SIZE_MB}MB")

        # Generate unique ID
        file_id = str(uuid.uuid4())
        new_name = f"{file_id}.pdf"
        new_path = self.storage_dir / new_name

        # Copy to storage directory
        import shutil
        shutil.copy2(file_path, new_path)

        # Get page count
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(new_path)
            num_pages = len(doc)
            doc.close()
        except Exception as e:
            logger.warning(f"Could not determine page count: {e}")
            num_pages = 0

        logger.info(f"Loaded PDF: {file_path.name} ({num_pages} pages, {file_size} bytes)")

        return PDFDocument(
            file_path=new_path,
            file_id=file_id,
            file_name=file_path.name,
            file_size=file_size,
            num_pages=num_pages
        )

    def load_from_bytes(self, file_bytes: bytes, file_name: str = "uploaded.pdf") -> PDFDocument:
        """
        Load PDF from bytes (uploaded file).

        Args:
            file_bytes: PDF file bytes
            file_name: Original file name

        Returns:
            PDFDocument object
        """
        # Validate PDF header
        if file_bytes[:5] != b'%PDF-':
            logger.error("Invalid PDF format")
            raise ValueError("Invalid PDF format")

        # Generate unique ID
        file_id = str(uuid.uuid4())
        new_name = f"{file_id}.pdf"
        file_path = self.storage_dir / new_name

        # Write to storage
        with open(file_path, 'wb') as f:
            f.write(file_bytes)

        file_size = len(file_bytes)

        # Get page count
        try:
            import fitz
            doc = fitz.open(file_path)
            num_pages = len(doc)
            doc.close()
        except Exception as e:
            logger.warning(f"Could not determine page count: {e}")
            num_pages = 0

        logger.info(f"Loaded PDF from bytes: {file_name} ({num_pages} pages, {file_size} bytes)")

        return PDFDocument(
            file_path=file_path,
            file_id=file_id,
            file_name=file_name,
            file_size=file_size,
            num_pages=num_pages
        )

    def delete(self, file_id: str) -> bool:
        """
        Delete a PDF file by ID.

        Args:
            file_id: PDF file ID

        Returns:
            True if deleted, False if not found
        """
        file_path = self.storage_dir / f"{file_id}.pdf"
        if file_path.exists():
            file_path.unlink()
            logger.info(f"Deleted PDF: {file_id}")
            return True
        return False

    def exists(self, file_id: str) -> bool:
        """Check if PDF exists."""
        file_path = self.storage_dir / f"{file_id}.pdf"
        return file_path.exists()


# Global instance
pdf_loader = PDFLoader()
