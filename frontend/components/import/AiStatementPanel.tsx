'use client';

import React, { useRef, useState } from 'react';
import Link from 'next/link';
import { AlertCircle, FileText, KeyRound, Sparkles } from 'lucide-react';
import { api } from '@/lib/api';
import { Button } from '@/components/ui/Button';
import { AiExtractedItem, ImportSettingsSummary, normalizeAiRows, ParsedImportRow } from '@/lib/importUtils';
import { ImportPreviewTable } from './ImportPreviewTable';

interface AiStatementPanelProps {
  settings: ImportSettingsSummary | null;
  isImporting: boolean;
  importProgress: number;
  onImportRows: (rows: ParsedImportRow[], setRows: React.Dispatch<React.SetStateAction<ParsedImportRow[]>>) => void;
  onRefreshSettings: () => void;
  onStartNewFile: () => void;
}

export function AiStatementPanel({
  settings,
  isImporting,
  importProgress,
  onImportRows,
  onRefreshSettings,
  onStartNewFile,
}: AiStatementPanelProps) {
  const [statementFile, setStatementFile] = useState<File | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [aiRows, setAiRows] = useState<ParsedImportRow[]>([]);
  const [aiError, setAiError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleStatementUpload = (file: File) => {
    setStatementFile(file);
    setAiError(null);
    onStartNewFile();
  };

  const handleRunAiExtraction = async () => {
    if (!statementFile) return;

    setIsAnalyzing(true);
    setAiError(null);

    const formData = new FormData();
    formData.append('file', statementFile);

    try {
      const response = await api.post<AiExtractedItem[]>('/api/import/statement', formData);
      setAiRows(normalizeAiRows(response || []));
      onRefreshSettings();
    } catch (err: any) {
      setAiError(err?.message || 'AI statement analysis failed.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl glass-card border border-white/10 p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-400 flex items-center justify-center flex-shrink-0">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <h4 className="text-sm font-bold text-white tracking-tight">
              Gemini 2.0 AI Document Extraction
            </h4>
            <p className="text-xs text-slate-400 mt-0.5">
              Upload PDF bank statements, e-bills, or credit card records. Gemini will automatically isolate recurring merchants, amounts, and cycles.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="text-right">
            <span className="text-[11px] text-slate-400 block font-medium">Quota Status</span>
            <span className="text-xs font-bold text-amber-300">
              {settings?.has_own_key
                ? 'Unlimited (BYOK Key)'
                : `${10 - (settings?.ai_imports_used || 0)} free remaining`}
            </span>
          </div>
          <Link href="/settings">
            <Button variant="outline" size="sm" icon={<KeyRound className="w-3.5 h-3.5" />}>
              Settings
            </Button>
          </Link>
        </div>
      </div>

      <div
        onClick={() => fileInputRef.current?.click()}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          if (e.dataTransfer.files?.[0]) handleStatementUpload(e.dataTransfer.files[0]);
        }}
        className="border-2 border-dashed border-white/15 hover:border-amber-500/50 bg-white/[0.015] hover:bg-white/[0.03] rounded-2xl p-8 text-center cursor-pointer transition-colors duration-200 group"
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.csv,.txt"
          aria-label="Statement file input"
          className="hidden"
          onChange={(e) => {
            if (e.target.files?.[0]) handleStatementUpload(e.target.files[0]);
          }}
        />
        <div className="w-14 h-14 rounded-2xl bg-amber-500/20 border border-amber-500/30 text-amber-400 mx-auto flex items-center justify-center mb-3 group-hover:scale-105 transition-transform">
          <FileText className="w-7 h-7" />
        </div>
        <h3 className="text-base font-bold text-white tracking-tight">
          {statementFile ? statementFile.name : 'Drop your bank statement PDF, CSV, or TXT'}
        </h3>
        <p className="text-xs text-slate-400 mt-1">
          Supports HDFC, ICICI, SBI, Chase, Amex, Revolut, or generic statement files up to 5MB.
        </p>

        {statementFile && (
          <div className="mt-4 inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-white/10 text-xs text-slate-200">
            <span>{(statementFile.size / 1024).toFixed(1)} KB</span>
            <span>•</span>
            <span className="text-emerald-400 font-semibold">Ready for extraction</span>
          </div>
        )}
      </div>

      {statementFile && (
        <div className="flex justify-center">
          <Button
            variant="primary"
            size="lg"
            onClick={handleRunAiExtraction}
            isLoading={isAnalyzing}
            icon={<Sparkles className="w-4 h-4 text-amber-300" />}
          >
            {isAnalyzing ? 'Analyzing Statement with AI...' : 'Extract Recurring Subscriptions'}
          </Button>
        </div>
      )}

      {aiError && (
        <div role="alert" className="p-4 rounded-2xl bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs flex items-center gap-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <div>
            <strong className="block">Extraction Error:</strong>
            <span>{aiError}</span>
          </div>
        </div>
      )}

      {aiRows.length > 0 && (
        <ImportPreviewTable
          title={`Detected Recurring Subscriptions (${aiRows.length})`}
          subtitle="Gemini identified the following charges as recurring. Verify or uncheck before importing."
          nameColumnLabel="Merchant"
          frequencyColumnLabel="Guessed Cycle"
          dateColumnLabel="Next Due"
          rows={aiRows}
          setRows={setAiRows}
          isImporting={isImporting}
          importProgress={importProgress}
          onImport={() => onImportRows(aiRows, setAiRows)}
        />
      )}
    </div>
  );
}
