// made by murari ambati
'use client';

import { useState, useCallback } from 'react';

interface AIResponse {
  content: string;
  tokens: number;
}

interface UseAIReturn {
  loading: boolean;
  error: string | null;
  result: AIResponse | null;
  generate: (feature: string, prompt: string, context?: string) => Promise<AIResponse | null>;
  reset: () => void;
}

export function useAI(): UseAIReturn {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AIResponse | null>(null);

  const generate = useCallback(async (feature: string, prompt: string, context?: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/api/ai', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ feature, prompt, context }),
      });
      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.error || `API error ${res.status}`);
      }
      const data: AIResponse = await res.json();
      setResult(data);
      return data;
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Failed to generate';
      setError(msg);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  const reset = useCallback(() => {
    setResult(null);
    setError(null);
  }, []);

  return { loading, error, result, generate, reset };
}
