'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { api } from '@/lib/api';

export interface SettingsData {
  currency: string;
  reminder_days: number;
  theme: string;
  notifications_enabled: boolean;
  has_own_key: boolean;
  ai_imports_used: number;
  ai_imports_limit: number;
}

export function useSettings() {
  const [settings, setSettings] = useState<SettingsData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSavingPrefs, setIsSavingPrefs] = useState(false);
  const [prefsSuccess, setPrefsSuccess] = useState(false);
  const [prefsError, setPrefsError] = useState<string | null>(null);

  const [currency, setCurrency] = useState('INR');
  const [reminderDays, setReminderDays] = useState(3);
  const [theme, setTheme] = useState('dark');
  const [notificationsEnabled, setNotificationsEnabled] = useState(true);

  const [geminiKeyInput, setGeminiKeyInput] = useState('');
  const [isSavingKey, setIsSavingKey] = useState(false);
  const [keyError, setKeyError] = useState<string | null>(null);
  const [keySuccess, setKeySuccess] = useState<string | null>(null);

  const [isExportingPdf, setIsExportingPdf] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  const fetchSettings = useCallback(() => {
    api
      .get<SettingsData>('/api/settings/')
      .then((data) => {
        setSettings(data);
        setCurrency(data.currency || 'INR');
        setReminderDays(data.reminder_days || 3);
        setTheme(data.theme || 'dark');
        setNotificationsEnabled(data.notifications_enabled ?? true);
      })
      .catch((err) => {
        console.error('Failed to load settings:', err);
      })
      .finally(() => {
        setIsLoading(false);
      });
  }, []);

  useEffect(() => {
    fetchSettings();
  }, [fetchSettings]);

  const handleSavePreferences = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSavingPrefs(true);
    setPrefsSuccess(false);
    setPrefsError(null);

    try {
      const updated = await api.put<SettingsData>('/api/settings/', {
        currency,
        reminder_days: Number(reminderDays),
        theme,
        notifications_enabled: notificationsEnabled,
      });
      setSettings(updated);
      setPrefsSuccess(true);
      setTimeout(() => setPrefsSuccess(false), 3000);
    } catch (err: any) {
      setPrefsError(err?.message || 'Failed to update preferences.');
    } finally {
      setIsSavingPrefs(false);
    }
  };

  const handleSaveGeminiKey = async (e: React.FormEvent) => {
    e.preventDefault();
    setKeyError(null);
    setKeySuccess(null);

    if (!geminiKeyInput.trim()) {
      setKeyError('Please enter a valid Gemini API key.');
      return;
    }

    setIsSavingKey(true);
    try {
      await api.post<{ has_own_key: boolean }>('/api/settings/gemini-key', {
        api_key: geminiKeyInput.trim(),
      });
      setGeminiKeyInput('');
      setKeySuccess('Gemini API key encrypted and activated successfully!');
      fetchSettings();
    } catch (err: any) {
      setKeyError(err?.message || 'Failed to save Gemini key.');
    } finally {
      setIsSavingKey(false);
    }
  };

  const handleRemoveGeminiKey = async () => {
    if (!window.confirm('Remove your personal Gemini API key and revert to standard tier?')) {
      return;
    }
    try {
      await api.delete('/api/settings/gemini-key');
      setKeySuccess('Custom Gemini key removed.');
      fetchSettings();
    } catch (err: any) {
      setKeyError(err?.message || 'Failed to remove Gemini key.');
    }
  };

  const handleExportJson = async () => {
    setExportError(null);
    try {
      const subscriptions = await api.get<any[]>('/api/subscriptions/');
      const dataStr = 'data:text/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(subscriptions, null, 2));
      const downloadAnchor = document.createElement('a');
      downloadAnchor.setAttribute('href', dataStr);
      downloadAnchor.setAttribute('download', `house_of_subscriptions_${new Date().toISOString().split('T')[0]}.json`);
      document.body.appendChild(downloadAnchor);
      downloadAnchor.click();
      downloadAnchor.remove();
    } catch {
      setExportError('Failed to export JSON.');
    }
  };

  const handleExportCsv = async () => {
    setExportError(null);
    try {
      const subscriptions = await api.get<any[]>('/api/subscriptions/');
      if (subscriptions.length === 0) {
        setExportError('No subscriptions to export.');
        return;
      }

      const headers = ['name', 'amount', 'currency', 'billing_frequency', 'next_renewal_date', 'category', 'status', 'is_trial', 'payment_method', 'notes'];
      const rows = subscriptions.map((s) => [
        `"${(s.name || '').replace(/"/g, '""')}"`,
        s.amount,
        `"${s.currency}"`,
        `"${s.billing_frequency}"`,
        `"${s.next_renewal_date}"`,
        `"${s.category}"`,
        `"${s.status}"`,
        s.is_trial,
        `"${(s.payment_method || '').replace(/"/g, '""')}"`,
        `"${(s.notes || '').replace(/"/g, '""')}"`,
      ]);

      const csvContent = 'data:text/csv;charset=utf-8,' + [headers.join(','), ...rows.map((e) => e.join(','))].join('\n');
      const downloadAnchor = document.createElement('a');
      downloadAnchor.setAttribute('href', encodeURI(csvContent));
      downloadAnchor.setAttribute('download', `house_of_subscriptions_${new Date().toISOString().split('T')[0]}.csv`);
      document.body.appendChild(downloadAnchor);
      downloadAnchor.click();
      downloadAnchor.remove();
    } catch {
      setExportError('Failed to export CSV.');
    }
  };

  const handleExportPdf = async () => {
    setExportError(null);
    setIsExportingPdf(true);
    try {
      const token = typeof window !== 'undefined' ? localStorage.getItem('hos_token') : null;
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
      const res = await fetch(`${apiUrl}/api/import/export-pdf`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error('PDF generation failed');
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `house_of_subscriptions_${new Date().toISOString().split('T')[0]}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch {
      setExportError('Failed to download PDF statement.');
    } finally {
      setIsExportingPdf(false);
    }
  };

  return {
    settings,
    isLoading,
    currency,
    setCurrency,
    reminderDays,
    setReminderDays,
    notificationsEnabled,
    setNotificationsEnabled,
    isSavingPrefs,
    prefsSuccess,
    prefsError,
    handleSavePreferences,
    geminiKeyInput,
    setGeminiKeyInput,
    isSavingKey,
    keyError,
    keySuccess,
    handleSaveGeminiKey,
    handleRemoveGeminiKey,
    isExportingPdf,
    exportError,
    handleExportJson,
    handleExportCsv,
    handleExportPdf,
  };
}
