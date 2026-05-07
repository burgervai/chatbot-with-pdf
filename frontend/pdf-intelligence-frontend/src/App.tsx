import { useState, useEffect, useCallback } from 'react';
import { FileText, MessageCircle, Upload, AlertCircle, CheckCircle } from 'lucide-react';
import { api, DocumentInfo, QueryResponse, HealthStatus } from './services/api';
import { FileUpload } from './components/FileUpload';
import { QueryInput } from './components/QueryInput';
import { ResultsDisplay } from './components/ResultsDisplay';
import { DocumentList } from './components/DocumentList';

type Tab = 'upload' | 'query' | 'documents';

function App() {
  const [activeTab, setActiveTab] = useState<Tab>('query');
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [result, setResult] = useState<QueryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isInitialized, setIsInitialized] = useState(false);

  // Initialize
  useEffect(() => {
    const init = async () => {
      try {
        const status = await api.healthCheck();
        setHealth(status);
        const docs = await api.listDocuments();
        setDocuments(docs);
      } catch (err) {
        setError('Failed to connect to server. Make sure the backend is running.');
      } finally {
        setIsInitialized(true);
      }
    };
    init();
  }, []);

  const handleUploadComplete = useCallback((doc: DocumentInfo) => {
    setDocuments((prev) => [...prev, doc]);
    setActiveTab('query');
    setError(null);
  }, []);

  const handleUploadError = useCallback((errorMsg: string) => {
    setError(errorMsg);
  }, []);

  const handleDeleteDocument = useCallback(async (docId: string) => {
    try {
      await api.deleteDocument(docId);
      setDocuments((prev) => prev.filter((d) => d.document_id !== docId));
    } catch (err) {
      setError('Failed to delete document');
    }
  }, []);

  const handleQuery = useCallback(async (question: string) => {
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await api.ask(question);
      setResult(response);
      if (!response.success) {
        setError(response.error_message || 'Query failed');
      }
    } catch (err) {
      setError('Failed to process query');
    } finally {
      setLoading(false);
    }
  }, []);

  if (!isInitialized) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-4 border-blue-600 border-t-transparent mx-auto mb-4"></div>
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-6xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <FileText className="w-8 h-8 text-blue-600" />
              <div>
                <h1 className="text-xl font-bold text-gray-900">PDF Intelligence</h1>
                <p className="text-sm text-gray-500">Ask questions about your documents</p>
              </div>
            </div>

            {/* Status */}
            <div className="flex items-center gap-2">
              {health?.llm_configured ? (
                <span className="flex items-center gap-1 text-sm text-green-600">
                  <CheckCircle className="w-4 h-4" />
                  LLM Ready
                </span>
              ) : (
                <span className="flex items-center gap-1 text-sm text-red-600">
                  <AlertCircle className="w-4 h-4" />
                  LLM Not Configured
                </span>
              )}
            </div>
          </div>

          {/* Tabs */}
          <nav className="flex gap-4 mt-4">
            {[
              { id: 'query' as Tab, label: 'Ask Questions', icon: MessageCircle },
              { id: 'upload' as Tab, label: 'Upload PDF', icon: Upload },
              { id: 'documents' as Tab, label: 'Documents', icon: FileText },
            ].map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                onClick={() => setActiveTab(id)}
                className={`
                  flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-colors
                  ${activeTab === id
                    ? 'bg-blue-100 text-blue-700'
                    : 'text-gray-600 hover:bg-gray-100'
                  }
                `}
              >
                <Icon className="w-4 h-4" />
                {label}
                {id === 'documents' && documents.length > 0 && (
                  <span className="bg-blue-600 text-white text-xs px-2 py-0.5 rounded-full">
                    {documents.length}
                  </span>
                )}
              </button>
            ))}
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-6xl mx-auto px-4 py-8">
        {/* Error Banner */}
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-xl flex items-center gap-3">
            <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0" />
            <p className="text-red-800">{error}</p>
          </div>
        )}

        {/* Tab Content */}
        {activeTab === 'upload' && (
          <div className="py-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-6 text-center">
              Upload a PDF Document
            </h2>
            <FileUpload
              onUploadComplete={handleUploadComplete}
              onError={handleUploadError}
            />
          </div>
        )}

        {activeTab === 'documents' && (
          <div className="py-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-6">
              Your Documents
            </h2>
            <DocumentList
              documents={documents}
              onDelete={handleDeleteDocument}
            />
          </div>
        )}

        {activeTab === 'query' && (
          <div className="space-y-8">
            {/* Query Input */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                Ask a Question
              </h2>
              <QueryInput
                onSubmit={handleQuery}
                disabled={!health?.llm_configured || documents.length === 0}
              />
              {documents.length === 0 && (
                <p className="mt-3 text-sm text-amber-600">
                  Please upload a PDF first to start asking questions.
                </p>
              )}
            </div>

            {/* Results */}
            {loading && (
              <div className="flex items-center justify-center py-12">
                <div className="animate-spin rounded-full h-8 w-8 border-4 border-blue-600 border-t-transparent"></div>
                <span className="ml-3 text-gray-600">Finding answer...</span>
              </div>
            )}

            {result && !loading && (
              <ResultsDisplay result={result} />
            )}
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="mt-auto border-t border-gray-200 bg-white py-4">
        <div className="max-w-6xl mx-auto px-4 text-center text-sm text-gray-500">
          PDF Intelligence System v1.0.0
        </div>
      </footer>
    </div>
  );
}

export default App;
