'use client';

import React from 'react';
import { Button } from '@/components/ui/Button';
import { BILLING_CYCLES, CATEGORIES } from '@/lib/constants';
import { ParsedImportRow } from '@/lib/importUtils';

interface ImportPreviewTableProps {
  title: string;
  subtitle: string;
  nameColumnLabel?: string;
  frequencyColumnLabel?: string;
  dateColumnLabel?: string;
  rows: ParsedImportRow[];
  setRows: React.Dispatch<React.SetStateAction<ParsedImportRow[]>>;
  isImporting: boolean;
  importProgress: number;
  onImport: () => void;
  secondaryAction?: React.ReactNode;
}

export function ImportPreviewTable({
  title,
  subtitle,
  nameColumnLabel = 'Name',
  frequencyColumnLabel = 'Frequency',
  dateColumnLabel = 'Renewal Date',
  rows,
  setRows,
  isImporting,
  importProgress,
  onImport,
  secondaryAction,
}: ImportPreviewTableProps) {
  const selectedCount = rows.filter((r) => r.selected).length;

  const updateRow = (index: number, patch: Partial<ParsedImportRow>) => {
    setRows((prev) => prev.map((row, idx) => (idx === index ? { ...row, ...patch } : row)));
  };

  return (
    <div className="rounded-2xl glass-card border border-white/10 p-6 space-y-4 animate-slide-up">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 border-b border-white/5">
        <div>
          <h3 className="text-base font-bold text-white tracking-tight">{title}</h3>
          <p className="text-xs text-slate-400 mt-0.5">{subtitle}</p>
        </div>

        <div className="flex items-center gap-2">
          {secondaryAction}
          <Button variant="primary" size="sm" isLoading={isImporting} onClick={onImport}>
            Import Selected ({selectedCount})
          </Button>
        </div>
      </div>

      {isImporting && (
        <div className="w-full bg-white/5 rounded-full h-2 overflow-hidden">
          <div
            className="bg-indigo-600 h-2 transition-all duration-300"
            style={{ width: `${importProgress}%` }}
          />
        </div>
      )}

      <div className="overflow-x-auto max-h-96 overflow-y-auto rounded-xl border border-white/10">
        <table className="w-full text-left text-xs text-slate-300">
          <thead className="sticky top-0 bg-slate-900 border-b border-white/10 z-10">
            <tr>
              <th className="p-3 w-10">
                <input
                  type="checkbox"
                  aria-label="Select all rows"
                  checked={rows.length > 0 && rows.every((r) => r.selected)}
                  onChange={(e) => setRows(rows.map((r) => ({ ...r, selected: e.target.checked })))}
                  className="w-4 h-4 rounded border-white/20 bg-white/5 text-indigo-600"
                />
              </th>
              <th className="p-3 font-semibold text-slate-200">{nameColumnLabel}</th>
              <th className="p-3 font-semibold text-slate-200">Amount</th>
              <th className="p-3 font-semibold text-slate-200">Currency</th>
              <th className="p-3 font-semibold text-slate-200">{frequencyColumnLabel}</th>
              <th className="p-3 font-semibold text-slate-200">{dateColumnLabel}</th>
              <th className="p-3 font-semibold text-slate-200">Category</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {rows.map((row, idx) => (
              <tr key={row.id} className={row.selected ? 'bg-indigo-500/[0.04]' : 'opacity-60'}>
                <td className="p-3">
                  <input
                    type="checkbox"
                    aria-label={`Select ${row.name}`}
                    checked={row.selected}
                    onChange={(e) => updateRow(idx, { selected: e.target.checked })}
                    className="w-4 h-4 rounded border-white/20 bg-white/5 text-indigo-600"
                  />
                </td>
                <td className="p-3">
                  <input
                    type="text"
                    value={row.name}
                    onChange={(e) => updateRow(idx, { name: e.target.value })}
                    className="bg-transparent border border-white/10 rounded px-2 py-1 text-white text-xs w-full focus:outline-none focus:border-indigo-500"
                  />
                </td>
                <td className="p-3">
                  <input
                    type="number"
                    step="0.01"
                    value={row.amount}
                    onChange={(e) => updateRow(idx, { amount: parseFloat(e.target.value) || 0 })}
                    className="bg-transparent border border-white/10 rounded px-2 py-1 text-white text-xs w-24 focus:outline-none focus:border-indigo-500"
                  />
                </td>
                <td className="p-3">
                  <input
                    type="text"
                    value={row.currency}
                    onChange={(e) => updateRow(idx, { currency: e.target.value.toUpperCase() })}
                    className="bg-transparent border border-white/10 rounded px-2 py-1 text-white text-xs w-16 focus:outline-none focus:border-indigo-500"
                  />
                </td>
                <td className="p-3">
                  <select
                    value={row.billing_frequency}
                    onChange={(e) => updateRow(idx, { billing_frequency: e.target.value })}
                    className="bg-slate-900 border border-white/10 rounded px-2 py-1 text-white text-xs focus:outline-none focus:border-indigo-500"
                  >
                    {BILLING_CYCLES.map((b) => (
                      <option key={b.id} value={b.id}>
                        {b.label}
                      </option>
                    ))}
                  </select>
                </td>
                <td className="p-3">
                  <input
                    type="date"
                    value={row.next_renewal_date}
                    onChange={(e) => updateRow(idx, { next_renewal_date: e.target.value })}
                    className="bg-transparent border border-white/10 rounded px-2 py-1 text-white text-xs focus:outline-none focus:border-indigo-500"
                  />
                </td>
                <td className="p-3">
                  <select
                    value={row.category}
                    onChange={(e) => updateRow(idx, { category: e.target.value })}
                    className="bg-slate-900 border border-white/10 rounded px-2 py-1 text-white text-xs focus:outline-none focus:border-indigo-500"
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.emoji} {c.label}
                      </option>
                    ))}
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
