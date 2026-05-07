# PDF Intelligence System

A comprehensive PDF intelligence system that allows you to upload PDF documents and ask questions about their content using AI-powered retrieval and generation.

## Features

- **PDF Upload & Processing**: Upload PDF files with automatic text extraction
- **OCR Support**: Process scanned PDFs with Tesseract OCR
- **Semantic Search**: Find relevant content using Sentence-BERT embeddings
- **Vector Database**: Fast similarity search with FAISS
- **LLM Integration**: Generate answers using Google Gemini
- **Validation Layer**: Ensure answer quality and confidence scoring
- **Modern UI**: React frontend with Tailwind CSS

## System Architecture

```
PDF → Chunk → Embed → Store
Query → Retrieve → Filter → LLM → Validate → Answer
```

## Phases Implemented (12 Phases)

| Phase | Component | Description |
|-------|-----------|-------------|
| 0 | System Definition | Constraints: "ONLY from PDF", "~3s latency" |
| 1 | PDF Ingestion | PyMuPDF, Tesseract OCR, text cleaning |
| 2 | Text Chunking | 300-500 tokens, page/section metadata |
| 3 | Embeddings | Sentence-BERT (all-MiniLM-L6-v2) |
| 4 | Vector Database | FAISS with similarity search |
| 5 | Retrieval Logic | Top-k retrieval, threshold filtering |
| 6 | LLM Integration | Gemini with strict prompts |
| 7 | Validation Layer | Grounding, confidence scoring |
| 8 | Optimization | Caching, < 3s latency target |
| 9 | Image Extraction | PDF image extraction |
| 10 | UI | React + Tailwind frontend |
| 11 | Testing | Unit tests for all modules |
| 12 | Enhancements | Query processing, filtering |

## Project Structure

```
pdf-intelligence-system/
├── app/
│   ├── main.py                   # FastAPI server entry point
│   ├── config.py                 # Configuration & system rules
│   ├── ingestion/                # PDF processing layer
│   │   ├── loader.py            # PDF file loading
│   │   ├── parser.py            # Text extraction (PyMuPDF)
│   │   ├── ocr.py               # OCR (Tesseract)
│   │   ├── cleaner.py           # Text cleaning
│   │   └── image_extractor.py    # Image extraction
│   ├── processing/              # Data preparation
│   │   ├── chunker.py           # Text chunking
│   │   ├── metadata.py          # Metadata management
│   │   └── embedder.py          # Sentence-BERT embeddings
│   ├── retrieval/              # Search system
│   │   ├── vector_store.py      # FAISS vector database
│   │   ├── retriever.py         # Top-k retrieval
│   │   ├── filter.py            # Threshold filtering
│   │   └── query_processor.py   # Query processing
│   ├── llm/                    # LLM interaction
│   │   ├── gemini_client.py     # Gemini API wrapper
│   │   ├── prompt_builder.py    # Prompt templates
│   │   └── response_parser.py   # Structured output parsing
│   ├── validation/              # Trust layer
│   │   ├── validator.py         # Answer grounding
│   │   ├── confidence.py        # Confidence scoring
│   │   └── fallback.py          # Error handling
│   ├── services/                # Pipeline orchestration
│   │   ├── pipeline.py          # Full QA pipeline
│   │   ├── ingestion_service.py # End-to-end ingestion
│   │   └── query_service.py     # Query handling
│   └── utils/                   # Helpers
│       ├── logger.py
│       ├── cache.py             # Query & embedding cache
│       └── constants.py
├── frontend/
│   └── pdf-intelligence-frontend/
│       └── src/
│           ├── components/
│           │   ├── FileUpload.tsx
│           │   ├── QueryInput.tsx
│           │   ├── ResultsDisplay.tsx
│           │   └── DocumentList.tsx
│           ├── services/
│           │   └── api.ts
│           └── App.tsx
├── scripts/                      # One-time scripts
│   ├── ingest_pdf.py            # CLI PDF ingestion
│   ├── build_index.py           # Build FAISS index
│   └── run_pipeline.py          # Test QA pipeline
├── tests/                        # Unit tests
│   ├── test_retrieval.py
│   ├── test_pipeline.py
│   └── test_validation.py
├── data/                         # Data storage
│   ├── raw/                     # Uploaded PDFs
│   ├── processed/               # Cleaned text + chunks
│   ├── embeddings/             # Stored vectors
│   └── images/                  # Extracted images
├── vector_db/                    # FAISS index files
├── .env                          # Environment variables
├── requirements.txt              # Python dependencies
├── run.sh                        # Start script
└── README.md
```

## Installation

### Backend

```bash
# Clone or navigate to project
cd pdf-intelligence-system

# Install Python dependencies
pip install -r requirements.txt
```

### Backend (recommended: virtual environment)

```bash
python -m venv .venv
```

Activate (Windows PowerShell):

```powershell
& .\.venv\Scripts\Activate.ps1
```

Then install:

```bash
pip install -r requirements.txt
```

### Frontend

```bash
cd frontend/pdf-intelligence-frontend
npm install
```

## Configuration

### Environment Variables

Create a `.env` file:

```bash
# Required for LLM functionality
GEMINI_API_KEY=your_gemini_api_key_here
```

### Getting a Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create an API key
3. Add it to your `.env` file

## Running the System

### Windows quick start (two terminals)

Terminal 1 (backend):

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Terminal 2 (frontend):

```powershell
cd "frontend\pdf-intelligence-frontend"
npm run dev
```

The UI should be available at the URL Vite prints (typically `http://localhost:5173`).

### Option 1: Start Backend Server

```bash
# Using the run script
chmod +x run.sh
./run.sh

# Or directly with uvicorn
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Option 2: CLI Scripts

```bash
# Ingest a PDF
python scripts/ingest_pdf.py /path/to/document.pdf --title "My Document"

# Build/search index
python scripts/build_index.py --list

# Test query pipeline
python scripts/run_pipeline.py --query "What is the main topic?"
```

## Troubleshooting

### PowerShell `cd` fails in paths with parentheses/spaces

If your folder path contains spaces or parentheses (e.g. `pdf-intelligence-system (2)`), always wrap it in quotes:

```powershell
cd "C:\\Users\\Niloy\\Downloads\\pdf-intelligence-system (2)\\pdf-intelligence-system (1)\\pdf-intelligence-system"
```

### Frontend cannot connect to backend

- Confirm backend is running: `http://localhost:8000/health`
- If backend is on a different host/port, set `VITE_API_URL` in `frontend/pdf-intelligence-frontend/.env`

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Root endpoint |
| GET | `/health` | Health check |
| POST | `/upload` | Upload PDF file |
| POST | `/ingest` | Ingest PDF from path |
| GET | `/documents` | List documents |
| DELETE | `/documents/{id}` | Delete document |
| POST | `/query` | Ask a question |
| GET | `/query/ready` | Check readiness |

### API Documentation

Once running, visit: `http://localhost:8000/docs`

## Usage

1. **Start the backend server**
2. **Open the frontend** (deployed or local)
3. **Upload a PDF document**
4. **Ask questions** about the content
5. **View results** with citations and confidence scores

## Output Format

The system returns structured responses:

```json
{
  "answer": "Direct answer to the question",
  "summary": "Brief summary of findings",
  "key_points": ["Point 1", "Point 2", "Point 3"],
  "citations": ["p.1", "p.3-5"],
  "confidence": 0.85,
  "sources": [...],
  "processing_time": 1.5,
  "success": true
}
```

## Core Constraints (Phase 0)

| Rule | Value |
|------|-------|
| Input | PDF only |
| Output | Answer, Summary, Key Points, Citations |
| Rule | "ONLY from PDF" / "Not available in document" |
| Target Latency | ~2-3 seconds |

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run specific test module
pytest tests/test_retrieval.py -v
pytest tests/test_pipeline.py -v
pytest tests/test_validation.py -v
```

## Technologies

| Component | Technology |
|-----------|------------|
| Backend | FastAPI, Python 3.9+ |
| PDF Processing | PyMuPDF |
| OCR | Tesseract |
| Embeddings | Sentence-BERT |
| Vector DB | FAISS |
| LLM | Google Gemini |
| Frontend | React 18, Tailwind CSS |
| Testing | pytest |

## Performance Targets

- **Query Latency**: < 3 seconds
- **Max Chunks to LLM**: 4
- **Similarity Threshold**: 0.3
- **Cache TTL**: 1 hour

## License

MIT License
