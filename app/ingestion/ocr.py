"""
OCR Module - Phase 1: PDF Ingestion
Handles OCR for scanned PDF pages using Tesseract
"""

import os
from pathlib import Path
from typing import List, Optional, Tuple
from dataclasses import dataclass

import fitz  # PyMuPDF
import numpy as np

from app.utils.logger import logger
from app.config import IngestionConfig, IMAGES_DIR

logger = logger

# Try to import pytesseract
try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
except ImportError:
    PYTESSERACT_AVAILABLE = False
    logger.warning("pytesseract not available, OCR will be limited")


@dataclass
class OCRResult:
    """Result of OCR operation on a page."""
    page_number: int
    text: str
    confidence: float
    is_successful: bool
    error_message: Optional[str] = None


class OCRProcessor:
    """
    Handles OCR (Optical Character Recognition) for scanned PDF pages.

    Uses Tesseract OCR via pytesseract.
    """

    def __init__(self, config: IngestionConfig = None):
        """
        Initialize OCR processor.

        Args:
            config: Ingestion configuration
        """
        self.config = config or IngestionConfig()

        if not PYTESSERACT_AVAILABLE:
            logger.warning("OCR processor initialized but pytesseract not available")

        # Set Tesseract command path if specified
        if hasattr(self.config, 'TESSERACT_CMD') and self.config.TESSERACT_CMD:
            if PYTESSERACT_AVAILABLE:
                pytesseract.pytesseract.tesseract_cmd = self.config.TESSERACT_CMD

    def is_available(self) -> bool:
        """Check if OCR is available."""
        if not PYTESSERACT_AVAILABLE:
            return False

        try:
            pytesseract.get_tesseract_version()
            return True
        except Exception:
            return False

    def ocr_image(
        self,
        image: np.ndarray,
        language: str = "eng",
        config: str = ""
    ) -> Tuple[str, float]:
        """
        Perform OCR on a single image.

        Args:
            image: Image as numpy array (RGB or grayscale)
            language: Tesseract language code
            config: Additional Tesseract configuration

        Returns:
            Tuple of (extracted_text, confidence_score)
        """
        if not PYTESSERACT_AVAILABLE:
            return "", 0.0

        try:
            # Get OCR data with confidence
            data = pytesseract.image_to_data(
                image,
                lang=language,
                config=config,
                output_type=pytesseract.Output.DICT
            )

            # Extract text and confidence
            text_parts = []
            confidences = []

            for i, conf in enumerate(data['conf']):
                if conf != '-1':  # -1 means no confidence
                    text = data['text'][i].strip()
                    if text:
                        text_parts.append(text)
                        confidences.append(float(conf))

            text = ' '.join(text_parts)
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

            return text, avg_confidence

        except Exception as e:
            logger.error(f"OCR failed: {e}")
            return "", 0.0

    def ocr_page(
        self,
        file_path: Path,
        page_number: int,
        language: str = "eng"
    ) -> OCRResult:
        """
        Perform OCR on a specific PDF page.

        Args:
            file_path: Path to PDF file
            page_number: Page number (1-indexed)
            language: OCR language

        Returns:
            OCRResult with extracted text
        """
        if not PYTESSERACT_AVAILABLE:
            return OCRResult(
                page_number=page_number,
                text="",
                confidence=0.0,
                is_successful=False,
                error_message="pytesseract not available"
            )

        try:
            # Open PDF and get page
            doc = fitz.open(str(file_path))
            page = doc[page_number - 1]

            # Render page to image
            zoom = 2.0  # Higher resolution for better OCR
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)

            # Convert to numpy array
            img = np.frombuffer("RGB", [pix.width, pix.height], pix.samples)
            img = img.reshape(pix.height, pix.width, 3)

            doc.close()

            # Perform OCR
            text, confidence = self.ocr_image(img, language=language)

            # Check confidence threshold
            is_successful = confidence >= self.config.OCR_CONFIDENCE_THRESHOLD

            if not is_successful:
                logger.warning(
                    f"Page {page_number} OCR confidence ({confidence:.1f}) "
                    f"below threshold ({self.config.OCR_CONFIDENCE_THRESHOLD})"
                )

            return OCRResult(
                page_number=page_number,
                text=text,
                confidence=confidence,
                is_successful=is_successful
            )

        except Exception as e:
            logger.error(f"OCR failed for page {page_number}: {e}")
            return OCRResult(
                page_number=page_number,
                text="",
                confidence=0.0,
                is_successful=False,
                error_message=str(e)
            )

    def ocr_scanned_pages(
        self,
        file_path: Path,
        scanned_page_numbers: List[int],
        language: str = "eng"
    ) -> List[OCRResult]:
        """
        Perform OCR on multiple scanned pages.

        Args:
            file_path: Path to PDF file
            scanned_page_numbers: List of page numbers to OCR
            language: OCR language

        Returns:
            List of OCRResult for each page
        """
        results = []

        for page_num in scanned_page_numbers:
            logger.info(f"Performing OCR on page {page_num}")
            result = self.ocr_page(file_path, page_num, language)
            results.append(result)

        successful = sum(1 for r in results if r.is_successful)
        logger.info(f"OCR completed: {successful}/{len(results)} pages successful")

        return results

    def enhance_image_for_ocr(self, image: np.ndarray) -> np.ndarray:
        """
        Apply preprocessing to enhance image for OCR.

        Args:
            image: Input image

        Returns:
            Enhanced image
        """
        try:
            import cv2

            # Convert to grayscale if needed
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            else:
                gray = image

            # Apply adaptive thresholding
            enhanced = cv2.adaptiveThreshold(
                gray, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY,
                11, 2
            )

            # Denoise
            denoised = cv2.fastNlMeansDenoising(enhanced)

            return denoised

        except ImportError:
            logger.warning("cv2 not available, skipping image enhancement")
            return image
        except Exception as e:
            logger.warning(f"Image enhancement failed: {e}")
            return image


# Global instance
ocr_processor = OCRProcessor()
