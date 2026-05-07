"""
Image Extractor - Phase 9: Image & Graph Handling
Extracts images from PDF files
"""

import io
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

import fitz  # PyMuPDF

from app.utils.logger import logger
from app.config import ImageConfig, IMAGES_DIR

logger = logger


@dataclass
class ExtractedImage:
    """Represents an extracted image from PDF."""
    image_id: str
    page_number: int
    width: int
    height: int
    format: str
    size_bytes: int
    file_path: Optional[Path] = None
    xref: Optional[int] = None
    position: Optional[Dict[str, float]] = None


class ImageExtractor:
    """
    Extracts images from PDF files.

    Features:
    - Extract all images with metadata
    - Save images to disk
    - Track image positions on pages
    - Generate basic captions using PIL
    """

    def __init__(self, config: ImageConfig = None, output_dir: Path = None):
        """
        Initialize image extractor.

        Args:
            config: Image configuration
            output_dir: Directory to save extracted images
        """
        self.config = config or ImageConfig()
        self.output_dir = output_dir or IMAGES_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def extract_from_page(
        self,
        file_path: Path,
        page_number: int,
        document_id: str,
        save_images: bool = True
    ) -> List[ExtractedImage]:
        """
        Extract all images from a specific page.

        Args:
            file_path: Path to PDF file
            page_number: Page number (1-indexed)
            document_id: Document identifier for folder naming
            save_images: Whether to save images to disk

        Returns:
            List of ExtractedImage objects
        """
        doc = fitz.open(str(file_path))
        page = doc[page_number - 1]
        images = []

        # Get image list from page
        image_list = page.get_images()

        for img_index, img in enumerate(image_list):
            xref = img[0]

            try:
                # Get base image
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                ext = base_image["ext"]
                width = base_image["width"]
                height = base_image["height"]

                # Skip small images
                if width < self.config.MIN_IMAGE_SIZE or height < self.config.MIN_IMAGE_SIZE:
                    logger.debug(f"Skipping small image: {width}x{height}")
                    continue

                # Create image object
                image_id = f"{document_id}_p{page_number}_img{img_index + 1}"
                file_path_saved = None

                if save_images:
                    # Save to disk
                    image_filename = f"{image_id}.{ext}"
                    image_full_path = self.output_dir / document_id
                    image_full_path.mkdir(exist_ok=True)

                    with open(image_full_path / image_filename, 'wb') as f:
                        f.write(image_bytes)

                    file_path_saved = image_full_path / image_filename

                # Get position on page
                img_rect = self._get_image_rect(page, xref)

                extracted = ExtractedImage(
                    image_id=image_id,
                    page_number=page_number,
                    width=width,
                    height=height,
                    format=ext,
                    size_bytes=len(image_bytes),
                    file_path=file_path_saved,
                    xref=xref,
                    position=img_rect
                )

                images.append(extracted)
                logger.info(f"Extracted image: {image_id} ({width}x{height})")

            except Exception as e:
                logger.error(f"Failed to extract image {img_index} on page {page_number}: {e}")

        doc.close()
        return images

    def extract_all(
        self,
        file_path: Path,
        document_id: str,
        save_images: bool = True
    ) -> List[ExtractedImage]:
        """
        Extract all images from entire PDF.

        Args:
            file_path: Path to PDF file
            document_id: Document identifier
            save_images: Whether to save images to disk

        Returns:
            List of all extracted images
        """
        logger.info(f"Extracting images from: {file_path}")

        doc = fitz.open(str(file_path))
        all_images = []

        for page_num in range(len(doc)):
            page_images = self.extract_from_page(
                file_path,
                page_num + 1,
                document_id,
                save_images
            )
            all_images.extend(page_images)

        doc.close()

        logger.info(f"Extracted {len(all_images)} images from {file_path}")
        return all_images

    def _get_image_rect(self, page: fitz.Page, xref: int) -> Dict[str, float]:
        """
        Get the rectangle position of an image on the page.

        Args:
            page: PyMuPDF page object
            xref: Image xref

        Returns:
            Dictionary with position info
        """
        try:
            # Get image positions
            image_info = page.get_image_info(xrefs=True)

            for info in image_info:
                if info.get('xref') == xref:
                    return {
                        'x': info.get('bbox', [0, 0, 0, 0])[0],
                        'y': info.get('bbox', [0, 0, 0, 0])[1],
                        'width': info.get('bbox', [0, 0, 0, 0])[2] - info.get('bbox', [0, 0, 0, 0])[0],
                        'height': info.get('bbox', [0, 0, 0, 0])[3] - info.get('bbox', [0, 0, 0, 0])[1],
                    }
        except Exception:
            pass

        return {'x': 0, 'y': 0, 'width': 0, 'height': 0}

    def generate_caption(self, image: ExtractedImage) -> str:
        """
        Generate a simple caption for an image.
        Note: This is a placeholder. In production, use BLIP or similar model.

        Args:
            image: ExtractedImage object

        Returns:
            Generated caption
        """
        # Basic caption based on metadata
        caption = f"Image from page {image.page_number}: {image.width}x{image.height} pixels"

        # Add format info
        if image.format.lower() in ['jpeg', 'jpg']:
            caption += " (JPEG)"
        elif image.format.lower() == 'png':
            caption += " (PNG)"

        return caption

    def get_image_statistics(self, images: List[ExtractedImage]) -> Dict[str, Any]:
        """
        Get statistics about extracted images.

        Args:
            images: List of extracted images

        Returns:
            Dictionary of statistics
        """
        if not images:
            return {
                "total_images": 0,
                "total_size_mb": 0,
                "avg_width": 0,
                "avg_height": 0,
                "format_distribution": {},
            }

        total_size = sum(img.size_bytes for img in images)
        avg_width = sum(img.width for img in images) / len(images)
        avg_height = sum(img.height for img in images) / len(images)

        format_dist = {}
        for img in images:
            format_dist[img.format] = format_dist.get(img.format, 0) + 1

        return {
            "total_images": len(images),
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "avg_width": round(avg_width, 1),
            "avg_height": round(avg_height, 1),
            "format_distribution": format_dist,
        }


# Global instance
image_extractor = ImageExtractor()
