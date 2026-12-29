'use client';

import React, { useRef, useState } from 'react';
import Papa from 'papaparse';
import { UploadCloud } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Select } from '@/components/ui/Select';
import { autoMatchColumns, ColumnMapping, normalizeCsvRows, ParsedImportRow } from '@/lib/importUtils';
import { ImportPreviewTable } from './ImportPreviewTable';

interface CsvImportPanelProps {
  defaultCurrency: string;
  isImporting: boolean;
  importProgress: number;
  onImportRows: (rows: ParsedImportRow[], setRows: React.Dispatch<React.SetStateAction<ParsedImportRow[]>>) => void;
  onStartNewFile: () => void;
}

export function CsvImportPanel({
  defaultCurrency,
  isImporting,
  importProgress,
  onImportRows,
  onStartNewFile,
}: CsvImportPanelProps) {
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [csvHeaders, setCsvHeaders] = useState<string[]>([]);
  const [csvRawData, setCsvRawData] = useState<Record<string, unknown>[]>([]);
  const [columnMapping, setColumnMapping] = useState<ColumnMapping>({
    name: '',
    amount: '',
    currency: '',
    frequency: '',
    date: '',
    category: '',
  });
  const [isMappingConfirmed, setIsMappingConfirmed] = useState(false);
  const [csvRows, setCsvRows] = useState<ParsedImportRow[]>([]);
  const [validationError, setValidationError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileUpload = (file: File) => {
    setCsvFile(file);
    setIsMappingConfirmed(false);
    setValidationError(null);
    onStartNewFile();

    Papa.parse(file, {
      header: true,
      skipEmptyLines: true,
      complete: (results) => {
        const headers = results.meta.fields || [];
        setCsvHeaders(headers);
        setCsvRawData((results.data as Record<string, unknown>[]) || []);
        setColumnMapping(autoMatchColumns(headers));
      },
      error: (err) => {
        setValidationError(`Failed to parse CSV: ${err.message}`);
      },
    });
  };

  const handleApplyMapping = () => {
    if (!columnMapping.name || !columnMapping.amount) {
      setValidationError('Please map at least Name and Amount columns.');
      return;
    }
    setValidationError(null);
    setCsvRows(normalizeCsvRows(csvRawData, columnMapping, defaultCurrency));
    setIsMappingConfirmed(true);
  };

  const columnOptions = (placeholder: string) => [
    { value: '', label: placeholder },
    ...csvHeaders.map((h) => ({ value: h, label: h })),
  ];

  return (
    <div className="space-y-6">
      <div
        onClick={() => fileInputRef.current?.click()}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          if (e.dataTransfer.files?.[0]) handleFileUpload(e.dataTransfer.files[0]);
        }}
        className="border-2 border-dashed border-white/15 hover:border-indigo-500/50 bg-white/[0.015] hover:bg-white/[0.03] rounded-2xl p-8 text-center cursor-pointer transition-colors duration-200 group"
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".csv"
          aria-label="CSV file input"
          className="hidden"
          onChange={(e) => {
            if (e.target.files?.[0]) handleFileUpload(e.target.files[0]);
          }}
        />
        <div className="w-14 h-14 rounded-2xl bg-indigo-600/20 border border-indigo-500/30 text-indigo-400 mx-auto flex items-center justify-center mb-3 group-hover:scale-105 transition-transform">
          <UploadCloud className="w-7 h-7" />
        </div>
        <h3 className="text-base font-bold text-white tracking-tight">
          {csvFile ? csvFile.name : 'Drop your CSV file here, or browse'}
        </h3>
        <p className="text-xs text-slate-400 mt-1">
          Supports statements exported from Mint, Rocket Money, Bobby, bank portals, or custom spreadsheets.
        </p>
      </div>

      {validationError && (
        <div role="alert" className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs">
          {validationError}
        </div>
      )}

      {csvHeaders.length > 0 && !isMappingConfirmed && (
        <div className="rounded-2xl glass-card border border-white/10 p-6 space-y-6 animate-slide-up">
          <div>
            <h3 className="text-base font-bold text-white tracking-tight">Map Columns</h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Select which columns in your CSV correspond to each subscription field.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <Select
              label="Subscription Name *"
              value={columnMapping.name}
              onChange={(e) => setColumnMapping({ ...columnMapping, name: e.target.value })}
              options={columnOptions('-- Select Column --')}
            />
            <Select
              label="Amount *"
              value={columnMapping.amount}
              onChange={(e) => setColumnMapping({ ...columnMapping, amount: e.target.value })}
              options={columnOptions('-- Select Column --')}
            />
            <Select
              label="Currency (Optional)"
              value={columnMapping.currency}
              onChange={(e) => setColumnMapping({ ...columnMapping, currency: e.target.value })}
              options={columnOptions(`-- Default (${defaultCurrency}) --`)}
            />
            <Select
              label="Frequency (Optional)"
              value={columnMapping.frequency}
              onChange={(e) => setColumnMapping({ ...columnMapping, frequency: e.target.value })}
              options={columnOptions('-- Default (Monthly) --')}
            />
            <Select
              label="Renewal Date (Optional)"
              value={columnMapping.date}
              onChange={(e) => setColumnMapping({ ...columnMapping, date: e.target.value })}
              options={columnOptions('-- Default (Today) --')}
            />
            <Select
              label="Category (Optional)"
              value={columnMapping.category}
              onChange={(e) => setColumnMapping({ ...columnMapping, category: e.target.value })}
              options={columnOptions('-- Default (Other) --')}
            />
          </div>

          <div>
            <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-2">
              Sample Data Preview (First 3 Rows)
            </span>
            <div className="overflow-x-auto rounded-xl border border-white/10">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-white/5 border-b border-white/10">
                  <tr>
                    {csvHeaders.map((h) => (
                      <th key={h} className="p-2.5 font-semibold text-slate-200">
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {csvRawData.slice(0, 3).map((row, rIdx) => (
                    <tr key={rIdx}>
                      {csvHeaders.map((h) => (
                        <td key={h} className="p-2.5 truncate max-w-[160px]">
                          {String(row[h] || '')}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="flex justify-end">
            <Button variant="primary" size="md" onClick={handleApplyMapping}>
              Confirm Mapping & Preview ({csvRawData.length} records)
            </Button>
          </div>
        </div>
      )}

      {isMappingConfirmed && csvRows.length > 0 && (
        <ImportPreviewTable
          title={`Verify Subscriptions (${csvRows.filter((r) => r.selected).length} selected)`}
          subtitle="Review and edit parsed items before adding them to your catalog."
          rows={csvRows}
          setRows={setCsvRows}
          isImporting={isImporting}
          importProgress={importProgress}
          onImport={() => onImportRows(csvRows, setCsvRows)}
          secondaryAction={
            <Button variant="ghost" size="sm" onClick={() => setIsMappingConfirmed(false)}>
              Adjust Mapping
            </Button>
          }
        />
      )}
    </div>
  );
}
