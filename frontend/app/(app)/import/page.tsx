'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { ArrowRight, CheckCircle2, FileSpreadsheet, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { CsvImportPanel } from '@/components/import/CsvImportPanel';
import { AiStatementPanel } from '@/components/import/AiStatementPanel';
import { useImportSubscriptions } from '@/hooks/useImportSubscriptions';

export default function ImportPage() {
  const [activeTab, setActiveTab] = useState<'csv' | 'ai'>('csv');
  const {
    settings,
    refreshSettings,
    isImporting,
    importProgress,
    importSummary,
    setImportSummary,
    importError,
    handleBatchImport,
  } = useImportSubscriptions();

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-black text-white tracking-tight">
            Import Subscriptions
          </h1>
          <p className="text-xs sm:text-sm text-slate-400 mt-1">
            Seamlessly bring your subscriptions from bank statements, credit card exports, or CSV spreadsheets.
          </p>
        </div>

        <Link href="/subscriptions">
          <Button variant="ghost" size="sm" icon={<ArrowRight className="w-4 h-4" />}>
            Go to Subscriptions
          </Button>
        </Link>
      </div>

      <div className="flex border-b border-white/10 gap-2">
        <button
          onClick={() => setActiveTab('csv')}
          className={`flex items-center gap-2 pb-3 px-4 text-sm font-semibold border-b-2 transition-all duration-200 ${
            activeTab === 'csv'
              ? 'border-indigo-500 text-white'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <FileSpreadsheet className="w-4 h-4" />
          <span>CSV Spreadsheet</span>
        </button>

        <button
          onClick={() => setActiveTab('ai')}
          className={`flex items-center gap-2 pb-3 px-4 text-sm font-semibold border-b-2 transition-all duration-200 ${
            activeTab === 'ai'
              ? 'border-indigo-500 text-white'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          <Sparkles className="w-4 h-4 text-amber-400" />
          <span>Bank Statement (AI Assistant)</span>
          {settings && (
            <span className="ml-1 text-[10px] px-2 py-0.5 rounded-full bg-white/10 text-slate-300">
              {settings.has_own_key
                ? 'Custom Key'
                : `${10 - settings.ai_imports_used}/10 left`}
            </span>
          )}
        </button>
      </div>

      {importError && (
        <div role="alert" className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs">
          {importError}
        </div>
      )}

      {importSummary && (
        <div className="p-4 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 flex items-center justify-between animate-fade-in">
          <div className="flex items-center gap-3">
            <CheckCircle2 className="w-5 h-5 text-emerald-400 flex-shrink-0" />
            <div>
              <span className="font-bold">Import Complete!</span> Successfully imported{' '}
              <strong>{importSummary.succeeded}</strong> of {importSummary.total} subscriptions.
            </div>
          </div>
          <Link href="/subscriptions">
            <Button variant="primary" size="sm">
              View Catalog
            </Button>
          </Link>
        </div>
      )}

      {activeTab === 'csv' ? (
        <CsvImportPanel
          defaultCurrency={settings?.currency || 'INR'}
          isImporting={isImporting}
          importProgress={importProgress}
          onImportRows={handleBatchImport}
          onStartNewFile={() => setImportSummary(null)}
        />
      ) : (
        <AiStatementPanel
          settings={settings}
          isImporting={isImporting}
          importProgress={importProgress}
          onImportRows={handleBatchImport}
          onRefreshSettings={refreshSettings}
          onStartNewFile={() => setImportSummary(null)}
        />
      )}
    </div>
  );
}
