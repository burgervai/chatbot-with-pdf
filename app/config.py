"""
Configuration settings for PDF Intelligence System
Phase 0: System Definition and Constraints
"""

  # or whatever flash was meant to be
import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
EMBEDDINGS_DIR = DATA_DIR / "embeddings"
IMAGES_DIR = DATA_DIR / "images"
VECTOR_DB_DIR = BASE_DIR / "vector_db"

# Create directories if they don't exist
for dir_path in [DATA_DIR, RAW_DIR, PROCESSED_DIR, EMBEDDINGS_DIR, IMAGES_DIR, VECTOR_DB_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# ============ PHASE 0: SYSTEM CONSTRAINTS ============
class SystemConfig:
    """Core system rules locked in Phase 0 - DO NOT CHANGE"""

    # Input/Output constraints
    INPUT_FORMAT = "PDF"
    OUTPUT_FIELDS = ["answer", "summary", "key_points", "citations"]

    # Content rules
    ANSWER_SOURCE = "ONLY from PDF"
    UNKNOWN_ANSWER = "Not available in document"

    # Target performance
    TARGET_LATENCY_SECONDS = 3.0
    MAX_LATENCY_SECONDS = 5.0

# ============ PHASE 1: PDF INGESTION CONFIG ============
class IngestionConfig:
    """PDF ingestion settings"""

    # Text extraction
    EXTRACT_IMAGES = True
    IMAGE_DPI = 300

    # OCR settings
    OCR_ENABLED = True
    OCR_LANGUAGES = "eng+osd"  # English + orientation detection
    OCR_CONFIDENCE_THRESHOLD = 60

    # Text cleaning
    REMOVE_EXTRA_WHITESPACE = True
    NORMALIZE_UNICODE = True
    REMOVE_CONTROL_CHARS = True

# ============ PHASE 2: CHUNKING CONFIG ============
class ChunkingConfig:
    """Text chunking settings"""

    # Chunk size (tokens, approximate)
    MIN_CHUNK_SIZE = 200
    MAX_CHUNK_SIZE = 500
    TARGET_CHUNK_SIZE = 350

    # Overlap for context preservation
    CHUNK_OVERLAP = 50

    # Preservation rules
    PRESERVE_PARAGRAPHS = True
    PRESERVE_SENTENCES = True
    MAX_CHUNK_LENGTH = 2000  # Characters

# ============ PHASE 3: EMBEDDINGS CONFIG ============
class EmbeddingConfig:
    """Sentence-BERT embedding settings"""

    MODEL_NAME = "all-MiniLM-L6-v2"
    EMBEDDING_DIM = 384
    BATCH_SIZE = 32
    DEVICE = "cpu"  # or "cuda" if available

# ============ PHASE 4: VECTOR DATABASE CONFIG ============
class VectorDBConfig:
    """FAISS vector database settings"""

    INDEX_TYPE = "Flat"  # or "IVF" for large datasets
    METRIC = "L2"  # or "IP" for inner product
    N_LISTS = 100  # For IVF index

    # Retrieval settings
    DEFAULT_TOP_K = 5
    MIN_SIMILARITY_THRESHOLD = 0.3
    MAX_SIMILARITY_THRESHOLD = 1.0

# ============ PHASE 5: RETRIEVAL CONFIG ============
class RetrievalConfig:
    """Retrieval logic settings"""

    # Top-k retrieval
    TOP_K = 5
    MIN_CHUNKS_FOR_ANSWER = 1
    MAX_CHUNKS_FOR_ANSWER = 5

    # Similarity thresholds
    HIGH_CONFIDENCE = 0.7
    MEDIUM_CONFIDENCE = 0.5
    LOW_CONFIDENCE = 0.3

    # Filter rules
    STRICT_THRESHOLD = True  # If True, return "Not available" if below threshold

# ============ PHASE 6: LLM CONFIG ============
class LLMConfig:
    """Gemini LLM settings"""

    # Model settings
    MODEL_NAME = "gemini-2.0-flash-lite"
    TEMPERATURE = 0.3
    MAX_TOKENS = 1024

    # Prompt settings
    INCLUDE_PAGE_NUMBERS = True
    INCLUDE_CITATIONS = True

    # Output constraints
    MAX_ANSWER_LENGTH = 500
    MAX_SUMMARY_LENGTH = 200
    MAX_KEY_POINTS = 5

# ============ PHASE 7: VALIDATION CONFIG ============
class ValidationConfig:
    """Validation layer settings"""

    # Confidence scoring
    MIN_CONFIDENCE_FOR_ACCEPT = 0.4
    MAX_CONFIDENCE_FOR_REJECT = 0.2

    # Validation rules
    CHECK_ANSWER_GROUNDING = True
    CHECK_CITATION_VALIDITY = True

    # Fallback behavior
    ALLOW_PARTIAL_ANSWERS = True

# ============ PHASE 8: OPTIMIZATION CONFIG ============
class OptimizationConfig:
    """Performance optimization settings"""

    # Caching
    ENABLE_QUERY_CACHE = True
    CACHE_TTL_SECONDS = 3600  # 1 hour
    MAX_CACHE_SIZE = 1000

    # Performance limits
    MAX_CHUNKS_TO_LLM = 4
    MAX_QUERY_TIME_SECONDS = 2.5

    # Preprocessing
    PREPROCESS_OFFLINE = True

# ============ PHASE 9: IMAGE HANDLING CONFIG ============
class ImageConfig:
    """Image and graph handling settings"""

    EXTRACT_IMAGES = True
    IMAGE_FORMATS = [".png", ".jpg", ".jpeg", ".webp"]
    GENERATE_CAPTIONS = True
    CAPTION_MODEL = "blip-base"
    MIN_IMAGE_SIZE = 100  # pixels

# ============ API CONFIG ============
class APIConfig:
    """API server settings"""

    HOST = "0.0.0.0"
    PORT = 8000
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"
    CORS_ORIGINS = ["*"]

    # File upload limits
    MAX_FILE_SIZE_MB = 50
    ALLOWED_EXTENSIONS = [".pdf"]

# ============ ENVIRONMENT VARIABLES ============
class EnvConfig:
    """Environment variable names"""

    GEMINI_API_KEY = "GEMINI_API_KEY"
    OPENAI_API_KEY = "OPENAI_API_KEY"
    TESSERACT_CMD = "TESSERACT_CMD"

# Export all configs
Config = type('Config', (), {
    'system': SystemConfig,
    'ingestion': IngestionConfig,
    'chunking': ChunkingConfig,
    'embedding': EmbeddingConfig,
    'vector_db': VectorDBConfig,
    'retrieval': RetrievalConfig,
    'llm': LLMConfig,
    'validation': ValidationConfig,
    'optimization': OptimizationConfig,
    'image': ImageConfig,
    'api': APIConfig,
    'env': EnvConfig,
})()
