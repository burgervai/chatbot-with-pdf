import { useState } from 'react';
import { CheckCircle, AlertCircle, Clock, FileText, Star, Brain, Lightbulb, Tags, MessageSquare } from 'lucide-react';
import { QueryResponse } from '../services/api';
import { AnswerVisualization } from './AnswerVisualization';
import { AnswerMap } from './AnswerMap';

interface ResultsDisplayProps {
  result: QueryResponse;
}

export function ResultsDisplay({ result }: ResultsDisplayProps) {
  const [showVisualization, setShowVisualization] = useState(false);

  if (!result.success) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-xl p-6">
        <div className="flex items-center gap-3 mb-4">
          <AlertCircle className="w-6 h-6 text-red-600" />
          <h3 className="text-lg font-semibold text-red-900">Error</h3>
        </div>
        <p className="text-red-700">{result.error_message || 'An error occurred'}</p>
      </div>
    );
  }

  const confidenceColor = result.confidence >= 0.7
    ? 'text-green-600 bg-green-100'
    : result.confidence >= 0.4
    ? 'text-yellow-600 bg-yellow-100'
    : 'text-red-600 bg-red-100';

  return (
    <div className="space-y-6">
      {/* Confidence & Time */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Star className={`w-5 h-5 ${confidenceColor.split(' ')[0]}`} />
          <span className={`px-3 py-1 rounded-full text-sm font-medium ${confidenceColor}`}>
            {Math.round(result.confidence * 100)}% Confidence
          </span>
        </div>
        <div className="flex items-center gap-2 text-gray-500">
          <Clock className="w-4 h-4" />
          <span className="text-sm">{result.processing_time.toFixed(2)}s</span>
        </div>
      </div>

      {/* Answer */}
      <div className="bg-white border border-gray-200 rounded-xl p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-3">Answer</h3>
        <p className="text-gray-700 leading-relaxed whitespace-pre-wrap">
          {result.answer}
        </p>
      </div>

      {/* Summary */}
      {result.summary && (
        <div className="bg-blue-50 border border-blue-200 rounded-xl p-6">
          <h3 className="text-lg font-semibold text-blue-900 mb-3">Summary</h3>
          <p className="text-blue-800">{result.summary}</p>
        </div>
      )}

      {/* Key Points */}
      {result.key_points.length > 0 && (
        <div className="bg-purple-50 border border-purple-200 rounded-xl p-6">
          <h3 className="text-lg font-semibold text-purple-900 mb-3">Key Points</h3>
          <ul className="space-y-2">
            {result.key_points.map((point, index) => (
              <li key={index} className="flex items-start gap-2">
                <CheckCircle className="w-5 h-5 text-purple-600 mt-0.5 flex-shrink-0" />
                <span className="text-purple-800">{point}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Visualization Toggle */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between bg-white border border-gray-200 rounded-xl p-6">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">Visualization</h3>
          <p className="text-sm text-gray-500">Render a chart-based view of how the answer was sourced.</p>
        </div>
        <button
          type="button"
          onClick={() => setShowVisualization((current) => !current)}
          className="inline-flex items-center justify-center rounded-full border border-blue-600 bg-blue-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-blue-700"
        >
          {showVisualization ? 'Hide visualization' : 'Show visualization'}
        </button>
      </div>

      {showVisualization && (
        <div className="space-y-6">
          {result.visualization && <AnswerMap definition={result.visualization} />}
          <AnswerVisualization result={result} />
        </div>
      )}

      {/* Citations */}
      {result.citations.length > 0 && (
        <div className="bg-gray-50 border border-gray-200 rounded-xl p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-3 flex items-center gap-2">
            <FileText className="w-5 h-5 text-gray-500" />
            Citations
          </h3>
          <p className="text-gray-700">
            Sources: {result.citations.join(', ')}
          </p>
        </div>
      )}

      {/* Entities / Deep Insights */}
      {result.entities && result.entities.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm">
          <h3 className="text-lg font-semibold text-slate-900 mb-4 flex items-center gap-2">
            <Tags className="w-5 h-5 text-blue-500" />
            Deep Insights
          </h3>
          <div className="grid gap-4 sm:grid-cols-2">
            {result.entities.map((entity, i) => (
              <div key={i} className="p-3 bg-slate-50 rounded-lg border border-slate-100">
                <p className="font-bold text-blue-700 text-sm">{entity.name}</p>
                <p className="text-xs text-slate-600 mt-1">{entity.description}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Related Questions */}
      {result.related_questions && result.related_questions.length > 0 && (
        <div className="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-100 rounded-xl p-6">
          <h3 className="text-lg font-semibold text-blue-900 mb-4 flex items-center gap-2">
            <MessageSquare className="w-5 h-5 text-blue-600" />
            Suggested Follow-ups
          </h3>
          <div className="flex flex-wrap gap-2">
            {result.related_questions.map((q, i) => (
              <button
                key={i}
                className="px-4 py-2 bg-white border border-blue-200 rounded-full text-sm text-blue-700 hover:bg-blue-50 transition shadow-sm"
                onClick={() => {
                  // In a real app, this would trigger a new query
                  console.log('Query:', q);
                }}
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Source Chunks */}
      {result.sources.length > 0 && (
        <div className="border border-gray-200 rounded-xl overflow-hidden">
          <div className="bg-gray-100 px-6 py-3 border-b border-gray-200">
            <h3 className="font-semibold text-gray-900 flex items-center gap-2">
              <FileText className="w-5 h-5" />
              Retrieved Sources
            </h3>
          </div>
          <div className="divide-y divide-gray-200">
            {result.sources.map((source, index) => (
              <div key={index} className="p-4">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-700">
                    Page {source.page_start}
                    {source.page_start !== source.page_end && ` - ${source.page_end}`}
                  </span>
                  <span className="text-xs text-gray-500">
                    Relevance: {Math.round(source.similarity * 100)}%
                  </span>
                </div>
                <p className="text-sm text-gray-600 line-clamp-3">
                  {source.text}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
