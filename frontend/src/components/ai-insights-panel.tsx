// made by murari ambati
'use client';

import { useState } from 'react';
import { useAI } from '@/hooks/use-ai';
import { Sparkles, Loader2, ChevronDown, ChevronUp, RotateCcw } from 'lucide-react';

interface AIInsightsPanelProps {
  feature: string;
  prompt: string;
  context?: string;
  title?: string;
  autoGenerate?: boolean;
}

export function AIInsightsPanel({ feature, prompt, context, title = 'AI Clinical Insights' }: AIInsightsPanelProps) {
  const { loading, error, result, generate, reset } = useAI();
  const [collapsed, setCollapsed] = useState(false);

  const handleGenerate = () => {
    generate(feature, prompt, context);
  };

  return (
    <div className="border border-blue-200 rounded-xl bg-gradient-to-br from-blue-50 to-indigo-50 overflow-hidden">
      <div className="flex items-center justify-between px-4 py-3 border-b border-blue-100">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-blue-600" />
          <h3 className="text-sm font-semibold text-blue-900">{title}</h3>
          {result && (
            <span className="text-[10px] px-1.5 py-0.5 bg-blue-100 text-blue-600 rounded-full">
              {result.tokens} tokens
            </span>
          )}
        </div>
        <div className="flex items-center gap-1">
          {result && (
            <>
              <button onClick={reset} className="p-1 hover:bg-blue-100 rounded text-blue-600" title="Reset">
                <RotateCcw className="h-3.5 w-3.5" />
              </button>
              <button onClick={() => setCollapsed(!collapsed)} className="p-1 hover:bg-blue-100 rounded text-blue-600">
                {collapsed ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronUp className="h-3.5 w-3.5" />}
              </button>
            </>
          )}
        </div>
      </div>

      {!result && !loading && !error && (
        <div className="p-4 text-center">
          <p className="text-sm text-blue-700 mb-3">Generate AI-powered clinical insights for this feature.</p>
          <button
            onClick={handleGenerate}
            className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors text-sm font-medium"
          >
            <Sparkles className="h-4 w-4" />
            Generate Insights
          </button>
        </div>
      )}

      {loading && (
        <div className="p-6 flex flex-col items-center gap-2">
          <Loader2 className="h-6 w-6 text-blue-600 animate-spin" />
          <p className="text-sm text-blue-600">Analyzing with AI...</p>
        </div>
      )}

      {error && (
        <div className="p-4">
          <div className="bg-red-50 border border-red-200 rounded-lg p-3">
            <p className="text-sm text-red-700">{error}</p>
            <button
              onClick={handleGenerate}
              className="mt-2 text-sm text-red-600 hover:text-red-800 underline"
            >
              Try again
            </button>
          </div>
        </div>
      )}

      {result && !collapsed && (
        <div className="p-4">
          <div className="max-w-none whitespace-pre-wrap text-sm text-gray-700 leading-relaxed">
            {result.content}
          </div>
        </div>
      )}
    </div>
  );
}
