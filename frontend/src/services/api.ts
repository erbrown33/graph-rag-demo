import axios from 'axios';
import type { ComparisonResult, DemoQuery } from '../types';

const API_BASE = import.meta.env.VITE_API_URL || '';

const api = axios.create({
  baseURL: API_BASE,
});

export async function fetchDemoQueries(): Promise<{
  queries: DemoQuery[];
  categories: Record<string, string>;
}> {
  const response = await api.get('/api/v1/demo/queries');
  return response.data;
}

export async function runComparison(query: string): Promise<ComparisonResult> {
  const response = await api.post('/api/v1/compare', { query });
  return response.data;
}

export async function checkHealth(): Promise<{
  status: string;
  services: Record<string, string>;
}> {
  const response = await api.get('/health/detailed');
  return response.data;
}

export function createComparisonStream(query: string): EventSource {
  const encodedQuery = encodeURIComponent(query);
  return new EventSource(`${API_BASE}/api/v1/compare/stream?query=${encodedQuery}`);
}
