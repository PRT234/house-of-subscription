'use client';

import React from 'react';
import { Download, FileText } from 'lucide-react';
import { Button } from '@/components/ui/Button';

interface DataExportSectionProps {
  isExportingPdf: boolean;
  exportError: string | null;
  onExportJson: () => void;
  onExportCsv: () => void;
  onExportPdf: () => void;
}

export function DataExportSection({
  isExportingPdf,
  exportError,
  onExportJson,
  onExportCsv,
  onExportPdf,
}: DataExportSectionProps) {
  return (
    <div className="rounded-2xl glass-card border border-white/10 p-6 space-y-4">
      <div className="flex items-center gap-3 pb-3 border-b border-white/5">
        <div className="w-9 h-9 rounded-xl bg-cyan-600/20 text-cyan-400 flex items-center justify-center border border-cyan-500/30">
          <Download className="w-5 h-5" />
        </div>
        <div>
          <h3 className="text-base font-bold text-white tracking-tight">Data Export & Backup</h3>
          <p className="text-xs text-slate-400 mt-0.5">Download your subscription history anytime</p>
        </div>
      </div>

      <p className="text-xs text-slate-300">
        House of Subscriptions is privacy-first. You own all your data. Export your entire catalog in open, portable formats with a single click.
      </p>

      {exportError && (
        <div role="alert" className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs">
          {exportError}
        </div>
      )}

      <div className="flex flex-wrap gap-3 pt-2">
        <Button variant="secondary" size="sm" onClick={onExportJson} icon={<Download className="w-3.5 h-3.5" />}>
          Export as JSON
        </Button>

        <Button variant="secondary" size="sm" onClick={onExportCsv} icon={<Download className="w-3.5 h-3.5" />}>
          Export as CSV Spreadsheet
        </Button>

        <Button
          variant="secondary"
          size="sm"
          onClick={onExportPdf}
          isLoading={isExportingPdf}
          icon={<FileText className="w-3.5 h-3.5 text-indigo-400" />}
        >
          Export as PDF Statement
        </Button>
      </div>
    </div>
  );
}
