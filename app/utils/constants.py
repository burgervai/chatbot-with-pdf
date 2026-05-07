"""
Constants for PDF Intelligence System
"""

# Phase 0: System Rules
SYSTEM_NAME = "PDF Intelligence System"
VERSION = "1.0.0"

# Output format constants
OUTPUT_ANSWER = "answer"
OUTPUT_SUMMARY = "summary"
OUTPUT_KEY_POINTS = "key_points"
OUTPUT_CITATIONS = "citations"

# Content rules
NOT_FOUND_MESSAGE = "Not available in document"
ERROR_MESSAGE = "An error occurred while processing your request."

# File extensions
SUPPORTED_EXTENSIONS = [".pdf"]
IMAGE_EXTENSIONS = [".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"]

# Text patterns for cleaning
EXTRA_WHITESPACE_PATTERN = r'\s+'
CONTROL_CHARS_PATTERN = r'[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f-\x9f]'
NEWLINE_PATTERN = r'\n+'

# Chunking markers
PARAGRAPH_BREAK = "\n\n"
SECTION_BREAK = "\n---\n"
CHUNK_BREAK = "\n\n"

# Prompt templates
SYSTEM_PROMPT_TEMPLATE = """You are a helpful assistant that answers questions based ONLY on the provided context.
If the answer is not in the context, respond with: "{not_found}"

Rules:
1. Answer ONLY using the provided context
2. Do NOT guess or make up information
3. Include relevant page numbers as citations
4. Keep answers concise but complete

Output format:
- Answer: [Your answer]
- Summary: [Brief summary of findings]
- Key Points: [3-5 bullet points]
- Citations: [Page numbers where information was found]
"""

QUERY_PROMPT_TEMPLATE = """Context:
{context}

Question: {question}

Provide your response in the following format:
Answer: [Your answer here]
Summary: [Brief summary]
Key Points:
- [Point 1]
- [Point 2]
- [Point 3]
Citations: [Page numbers]
"""

# API messages
UPLOAD_SUCCESS = "PDF uploaded successfully"
UPLOAD_ERROR = "Failed to upload PDF"
PROCESSING = "Processing PDF..."
QUERY_PROCESSING = "Finding relevant information..."
READY = "System ready"

# Error codes
ERROR_PDF_NOT_FOUND = "PDF001"
ERROR_EXTRACTION_FAILED = "PDF002"
ERROR_EMBEDDING_FAILED = "EMB001"
ERROR_RETRIEVAL_FAILED = "RET001"
ERROR_LLM_FAILED = "LLM001"
ERROR_VALIDATION_FAILED = "VAL001"

# Status codes
STATUS_PENDING = "pending"
STATUS_PROCESSING = "processing"
STATUS_COMPLETED = "completed"
STATUS_FAILED = "failed"

# Similarity thresholds
SIMILARITY_HIGH = 0.7
SIMILARITY_MEDIUM = 0.5
SIMILARITY_LOW = 0.3

# Cache keys
CACHE_KEY_PREFIX = "pdf_intelligence"
CACHE_KEY_QUERY = f"{CACHE_KEY_PREFIX}_query"
CACHE_KEY_EMBEDDING = f"{CACHE_KEY_PREFIX}_embedding"
CACHE_KEY_RESULT = f"{CACHE_KEY_PREFIX}_result"
