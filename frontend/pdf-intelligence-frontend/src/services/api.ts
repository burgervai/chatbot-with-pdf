// API service for PDF Intelligence System

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export interface DocumentInfo {
  document_id: string;
  title: string;
  num_chunks: number;
  num_pages: number;
}

export interface QueryResponse {
  answer: string;
  summary: string;
  key_points: string[];
  citations: string[];
  confidence: number;
  sources: Array<{
    chunk_id: string;
    text: string;
    page_start: number;
    page_end: number;
    similarity: number;
  }>;
  visualization?: string;
  related_questions?: string[];
  entities?: Array<{ name: string; description: string }>;
  processing_time: number;
  success: boolean;
  error_message?: string;
}

export interface HealthStatus {
  status: string;
  llm_configured: boolean;
  documents_loaded: number;
  chunks_loaded: number;
}

export const api = {
  // Health check
  async healthCheck(): Promise<HealthStatus> {
    const response = await fetch(`${API_BASE_URL}/health`);
    return response.json();
  },

  // Document operations
  async uploadPdf(file: File, title?: string): Promise<DocumentInfo> {
    const formData = new FormData();
    formData.append('file', file);
    if (title) formData.append('title', title);

    const response = await fetch(`${API_BASE_URL}/upload`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      throw new Error('Upload failed');
    }

    return response.json();
  },

  async listDocuments(): Promise<DocumentInfo[]> {
    const response = await fetch(`${API_BASE_URL}/documents`);
    return response.json();
  },

  async deleteDocument(documentId: string): Promise<void> {
    await fetch(`${API_BASE_URL}/documents/${documentId}`, {
      method: 'DELETE',
    });
  },

  // Query operations
  async ask(question: string, documentId?: string): Promise<QueryResponse> {
    const response = await fetch(`${API_BASE_URL}/query`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ question, document_id: documentId }),
    });

    return response.json();
  },

  async checkReady(): Promise<{ ready: boolean; embeddings_loaded: boolean }> {
    const response = await fetch(`${API_BASE_URL}/query/ready`);
    return response.json();
  },
};
