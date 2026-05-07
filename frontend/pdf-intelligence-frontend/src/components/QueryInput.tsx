import { useState, FormEvent } from 'react';
import { Send, Loader2 } from 'lucide-react';

interface QueryInputProps {
  onSubmit: (question: string) => Promise<void>;
  disabled?: boolean;
}

export function QueryInput({ onSubmit, disabled }: QueryInputProps) {
  const [question, setQuestion] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!question.trim() || disabled || isLoading) return;

    setIsLoading(true);
    try {
      await onSubmit(question);
      setQuestion('');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="w-full">
      <div className="relative">
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask a question about your PDF..."
          disabled={disabled || isLoading}
          className={`
            w-full px-6 py-4 pr-14 text-lg border-2 rounded-xl shadow-sm
            focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none
            transition-all duration-200
            ${disabled ? 'bg-gray-100 cursor-not-allowed' : 'bg-white'}
            ${isLoading ? 'border-blue-300' : 'border-gray-200'}
          `}
        />
        <button
          type="submit"
          disabled={!question.trim() || disabled || isLoading}
          className={`
            absolute right-2 top-1/2 -translate-y-1/2 p-3 rounded-lg
            transition-all duration-200
            ${question.trim() && !disabled && !isLoading
              ? 'bg-blue-600 text-white hover:bg-blue-700'
              : 'bg-gray-200 text-gray-400 cursor-not-allowed'
            }
          `}
        >
          {isLoading ? (
            <Loader2 className="w-5 h-5 animate-spin" />
          ) : (
            <Send className="w-5 h-5" />
          )}
        </button>
      </div>
      <p className="mt-2 text-sm text-gray-500">
        Press Enter to submit your question
      </p>
    </form>
  );
}
