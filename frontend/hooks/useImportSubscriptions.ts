'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { ImportSettingsSummary, ParsedImportRow } from '@/lib/importUtils';

export function useImportSubscriptions() {
  const [settings, setSettings] = useState<ImportSettingsSummary | null>(null);
  const [isImporting, setIsImporting] = useState(false);
  const [importProgress, setImportProgress] = useState(0);
  const [importSummary, setImportSummary] = useState<{ total: number; succeeded: number } | null>(null);
  const [importError, setImportError] = useState<string | null>(null);

  const refreshSettings = useCallback(() => {
    api
      .get<ImportSettingsSummary>('/api/settings/')
      .then((data) => setSettings(data))
      .catch(() => {
        // Ignore if unauthenticated
      });
  }, []);

  useEffect(() => {
    refreshSettings();
  }, [refreshSettings]);

  const handleBatchImport = useCallback(
    async (
      rows: ParsedImportRow[],
      setRows: React.Dispatch<React.SetStateAction<ParsedImportRow[]>>,
    ) => {
      const selectedRows = rows.filter((r) => r.selected);
      if (selectedRows.length === 0) {
        setImportError('Please select at least one subscription to import.');
        return;
      }

      setImportError(null);
      setIsImporting(true);
      setImportProgress(0);
      setImportSummary(null);

      let successCount = 0;
      const total = selectedRows.length;

      for (let i = 0; i < total; i++) {
        const row = selectedRows[i];
        try {
          await api.post('/api/subscriptions/', {
            name: row.name,
            amount: row.amount,
            currency: row.currency,
            billing_frequency: row.billing_frequency,
            next_renewal_date: row.next_renewal_date,
            category: row.category,
            status: 'active',
            is_trial: false,
            notes: 'Imported via House of Subscriptions',
          });
          successCount++;
        } catch (err) {
          console.error(`Failed to import ${row.name}:`, err);
        }
        setImportProgress(Math.round(((i + 1) / total) * 100));
      }

      setIsImporting(false);
      setImportSummary({ total, succeeded: successCount });
      setRows((prev) => prev.map((r) => (r.selected ? { ...r, selected: false } : r)));
    },
    [],
  );

  return {
    settings,
    refreshSettings,
    isImporting,
    importProgress,
    importSummary,
    setImportSummary,
    importError,
    handleBatchImport,
  };
}
