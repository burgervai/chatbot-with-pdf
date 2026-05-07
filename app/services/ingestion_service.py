"""
Ingestion Service - Handles PDF upload, parsing, chunking, embedding, and storage
"""

import io
import uuid
from typing import Dict, Any, List
from dataclasses import dataclass

import fitz
import pytesseract
from PIL import Image

from app.utils.logger import logger
from app.processing.embedder import embedder
from app.retrieval.vector_store import vector_store

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


@dataclass
class IngestionResult:
    id: str
    filename: str
    title: str
    pages: int
    num_chunks: int


class IngestionService:
    def __init__(self):
        self.documents: Dict[str, Dict[str, Any]] = {}

    def ingest_from_bytes(
        self,
        file_bytes: bytes,
        filename: str = None,
        title: str = None
    ) -> IngestionResult:
        logger.info(f"Starting ingestion for file: {filename}")
        document_id = str(uuid.uuid4())

        try:
            doc = fitz.open(stream=file_bytes, filetype="pdf")
            pages = len(doc)
            full_text = ""

            for page_num, page in enumerate(doc):
                text = page.get_text("text")

                if not text or not text.strip():
                    logger.warning(f"Page {page_num}: No text found, using OCR...")
                    try:
                        pix = page.get_pixmap()
                        image = Image.open(io.BytesIO(pix.tobytes("png")))
                        text = pytesseract.image_to_string(image)
                    except Exception as e:
                        logger.warning(f"OCR failed for page {page_num} (Tesseract may not be installed). Skipping OCR. Error: {e}")
                        text = ""

                full_text += text + "\n"

            if not full_text.strip():
                raise ValueError("No extractable text found in PDF")

            chunks = self._chunk_text(full_text, document_id, chunk_size=1000, overlap=100)

            embeddings = embedder.embed_batch([c["text"] for c in chunks])

            vector_store.add_embeddings(embeddings, chunks, document_id=document_id)

            doc_data = {
                "id": document_id,
                "filename": filename,
                "title": title or filename,
                "pages": pages,
                "num_chunks": len(chunks)
            }
            self.documents[document_id] = doc_data

            logger.info(f"Processed document: {document_id}, chunks: {len(chunks)}")
            return IngestionResult(**doc_data)

        except Exception as e:
            logger.error(f"Ingestion failed: {e}")
            raise

    def _chunk_text(
        self,
        text: str,
        document_id: str,
        chunk_size: int = 1000,
        overlap: int = 100
    ) -> List[Dict[str, Any]]:
        chunks = []
        start = 0
        chunk_id = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "chunk_id": f"{document_id}_chunk_{chunk_id}",
                    "text": chunk_text,
                    "page_start": 0,
                    "page_end": 0,
                    "document_id": document_id,
                    "metadata": {}
                })
                chunk_id += 1

            start += chunk_size - overlap

        return chunks

    def remove_document(self, document_id: str) -> bool:
        try:
            vector_store.delete_document(document_id)
            self.documents.pop(document_id, None)
            return True
        except Exception as e:
            logger.error(f"Delete failed: {e}")
            return False

    def list_documents(self):
        return list(self.documents.values())


ingestion_service = IngestionService()