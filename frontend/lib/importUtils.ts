import { CATEGORIES } from './constants';

export interface ParsedImportRow {
  id: string;
  selected: boolean;
  name: string;
  amount: number;
  currency: string;
  billing_frequency: string;
  next_renewal_date: string;
  category: string;
}

export interface ColumnMapping {
  name: string;
  amount: string;
  currency: string;
  frequency: string;
  date: string;
  category: string;
}

export interface ImportSettingsSummary {
  has_own_key: boolean;
  ai_imports_used: number;
  ai_imports_limit: number;
  currency: string;
}

const VALID_FREQUENCIES = new Set(['weekly', 'monthly', 'quarterly', 'yearly']);

function matchHeader(headers: string[], keywords: string[]): string {
  return headers.find((h) => keywords.some((kw) => h.toLowerCase().includes(kw))) || '';
}

export function autoMatchColumns(headers: string[]): ColumnMapping {
  return {
    name: matchHeader(headers, ['name', 'merchant', 'service', 'subscription', 'description', 'title']),
    amount: matchHeader(headers, ['amount', 'cost', 'price', 'fee', 'charge', 'total', 'bill']),
    currency: matchHeader(headers, ['currency', 'curr']),
    frequency: matchHeader(headers, ['frequency', 'period', 'cycle', 'interval', 'billing']),
    date: matchHeader(headers, ['renewal', 'date', 'next', 'due', 'billing date']),
    category: matchHeader(headers, ['category', 'type', 'genre']),
  };
}

function normalizeDate(rawValue: unknown, fallbackDate: string): string {
  const raw = String(rawValue ?? '').trim();
  if (!raw) return fallbackDate;
  if (/^\d{4}-\d{2}-\d{2}$/.test(raw)) return raw;
  const parsed = new Date(raw);
  if (!Number.isNaN(parsed.getTime())) {
    return parsed.toISOString().split('T')[0];
  }
  return fallbackDate;
}

export function normalizeCsvRows(
  rawData: Record<string, unknown>[],
  mapping: ColumnMapping,
  defaultCurrency = 'INR',
  referenceDate?: string,
): ParsedImportRow[] {
  const today = referenceDate || new Date().toISOString().split('T')[0];
  const stamp = Date.now();

  return rawData
    .map((row, idx) => {
      const rawName = String(row[mapping.name] ?? '').trim();
      const rawAmount = parseFloat(String(row[mapping.amount] ?? '').replace(/[^0-9.-]+/g, '')) || 0;
      const rawCurrency =
        mapping.currency && row[mapping.currency]
          ? String(row[mapping.currency]).trim().toUpperCase()
          : defaultCurrency;
      const rawFreq =
        mapping.frequency && row[mapping.frequency]
          ? String(row[mapping.frequency]).trim().toLowerCase()
          : 'monthly';
      const rawCategory =
        mapping.category && row[mapping.category]
          ? String(row[mapping.category]).trim().toLowerCase()
          : 'other';

      return {
        id: `csv-${idx}-${stamp}`,
        selected: rawAmount > 0 && Boolean(rawName),
        name: rawName || 'Untitled Subscription',
        amount: Math.abs(rawAmount),
        currency: rawCurrency || defaultCurrency,
        billing_frequency: VALID_FREQUENCIES.has(rawFreq) ? rawFreq : 'monthly',
        next_renewal_date: mapping.date && row[mapping.date] ? normalizeDate(row[mapping.date], today) : today,
        category: CATEGORIES.some((c) => c.id === rawCategory) ? rawCategory : 'other',
      };
    })
    .filter((row) => row.amount > 0);
}

export interface AiExtractedItem {
  merchant?: string;
  amount?: number;
  currency?: string;
  frequency_guess?: string;
  date?: string;
}

export function normalizeAiRows(items: AiExtractedItem[], referenceDate?: string): ParsedImportRow[] {
  const today = referenceDate || new Date().toISOString().split('T')[0];
  const stamp = Date.now();

  return (items || []).map((item, idx) => {
    const freq = String(item.frequency_guess || '').toLowerCase();
    return {
      id: `ai-${idx}-${stamp}`,
      selected: true,
      name: item.merchant || 'Subscription',
      amount: Math.abs(Number(item.amount) || 0),
      currency: (item.currency || 'INR').toUpperCase(),
      billing_frequency: VALID_FREQUENCIES.has(freq) ? freq : 'monthly',
      next_renewal_date: item.date ? normalizeDate(item.date, today) : today,
      category: 'other',
    };
  });
}
