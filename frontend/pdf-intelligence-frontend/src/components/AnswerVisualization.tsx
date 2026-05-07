import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, Cell } from 'recharts';
import { QueryResponse } from '../services/api';

interface AnswerVisualizationProps {
  result: QueryResponse;
}

const getSourceLabel = (pageStart: number, pageEnd: number) =>
  pageStart === pageEnd ? `Page ${pageStart}` : `Pages ${pageStart}-${pageEnd}`;

export function AnswerVisualization({ result }: AnswerVisualizationProps) {
  const chartData = result.sources
    .slice(0, 6)
    .map((source, index) => ({
      page: source.page_start > 0 ? getSourceLabel(source.page_start, source.page_end) : `Source ${index + 1}`,
      relevance: Math.round(source.similarity * 100),
    }));

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-sm text-gray-500">Answer visualization</p>
          <h3 className="text-lg font-semibold text-gray-900">Source relevance and confidence</h3>
        </div>
        <div className="w-full sm:w-72">
          <p className="text-xs uppercase tracking-[0.2em] text-gray-500">Confidence</p>
          <div className="mt-2 h-3 overflow-hidden rounded-full bg-gray-100">
            <div
              className="h-full rounded-full bg-blue-600 transition-all duration-300"
              style={{ width: `${Math.round(result.confidence * 100)}%` }}
            />
          </div>
          <p className="mt-2 text-sm font-semibold text-gray-700">
            {Math.round(result.confidence * 100)}% confidence
          </p>
        </div>
      </div>

      {chartData.length > 0 ? (
        <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_auto]">
          <div className="h-64 rounded-3xl bg-slate-50 p-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={chartData}
                layout="vertical"
                margin={{ top: 10, right: 16, bottom: 10, left: 10 }}
              >
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis type="number" tickFormatter={(value) => `${value}%`} />
                <YAxis dataKey="page" type="category" width={90} />
                <Tooltip formatter={(value: number) => `${value}%`} />
                <Bar dataKey="relevance" radius={[8, 8, 8, 8]} fill="#2563eb">
                  {chartData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.relevance >= 80 ? '#1d4ed8' : entry.relevance >= 50 ? '#3b82f6' : '#60a5fa'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="rounded-3xl bg-slate-50 p-5 border border-slate-200">
            <p className="text-sm font-semibold text-slate-900">Visualization details</p>
            <ul className="mt-4 space-y-3 text-sm text-slate-700">
              <li>
                <span className="font-medium text-slate-900">Top sources:</span> {chartData.length}
              </li>
              <li>
                <span className="font-medium text-slate-900">Key points:</span> {result.key_points.length}
              </li>
              <li>
                <span className="font-medium text-slate-900">Answer length:</span>{' '}
                {result.answer.trim().split(/\s+/).filter(Boolean).length} words
              </li>
            </ul>
          </div>
        </div>
      ) : (
        <div className="mt-6 rounded-3xl bg-slate-50 p-6 text-sm text-slate-600 border border-slate-200">
          No source relevance data is available to visualize.
        </div>
      )}
    </div>
  );
}
