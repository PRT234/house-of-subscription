'use client';

import React from 'react';
import { CheckCircle2, Settings as SettingsIcon } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Select } from '@/components/ui/Select';

interface PreferencesSectionProps {
  currency: string;
  setCurrency: (val: string) => void;
  reminderDays: number;
  setReminderDays: (val: number) => void;
  notificationsEnabled: boolean;
  setNotificationsEnabled: (val: boolean) => void;
  isSavingPrefs: boolean;
  prefsSuccess: boolean;
  prefsError: string | null;
  onSubmit: (e: React.FormEvent) => void;
}

export function PreferencesSection({
  currency,
  setCurrency,
  reminderDays,
  setReminderDays,
  notificationsEnabled,
  setNotificationsEnabled,
  isSavingPrefs,
  prefsSuccess,
  prefsError,
  onSubmit,
}: PreferencesSectionProps) {
  return (
    <div className="rounded-2xl glass-card border border-white/10 p-6 space-y-5">
      <div className="flex items-center justify-between pb-3 border-b border-white/5">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-purple-600/20 text-purple-400 flex items-center justify-center border border-purple-500/30">
            <SettingsIcon className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white tracking-tight">General Preferences</h3>
            <p className="text-xs text-slate-400 mt-0.5">Customize currency and renewal reminders</p>
          </div>
        </div>

        {prefsSuccess && (
          <span className="text-xs text-emerald-400 font-semibold flex items-center gap-1.5 animate-fade-in">
            <CheckCircle2 className="w-4 h-4" />
            <span>Saved!</span>
          </span>
        )}
      </div>

      {prefsError && (
        <div role="alert" className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs">
          {prefsError}
        </div>
      )}

      <form onSubmit={onSubmit} className="space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Select
            label="Default Currency"
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
            options={[
              { value: 'INR', label: 'INR (₹ - Indian Rupee)' },
              { value: 'USD', label: 'USD ($ - US Dollar)' },
              { value: 'EUR', label: 'EUR (€ - Euro)' },
              { value: 'GBP', label: 'GBP (£ - British Pound)' },
            ]}
          />

          <Select
            label="Renewal Alert Threshold"
            value={String(reminderDays)}
            onChange={(e) => setReminderDays(Number(e.target.value))}
            options={[
              { value: '1', label: '1 day in advance' },
              { value: '2', label: '2 days in advance' },
              { value: '3', label: '3 days in advance (Recommended)' },
              { value: '5', label: '5 days in advance' },
              { value: '7', label: '7 days in advance' },
            ]}
          />
        </div>

        <div className="p-4 rounded-xl bg-white/[0.02] border border-white/5 flex items-center justify-between">
          <div>
            <span className="text-xs font-semibold text-white block">Banner Notifications</span>
            <span className="text-[11px] text-slate-400">
              Display top banner alert when subscriptions are scheduled for renewal
            </span>
          </div>
          <input
            type="checkbox"
            aria-label="Banner Notifications"
            checked={notificationsEnabled}
            onChange={(e) => setNotificationsEnabled(e.target.checked)}
            className="w-4 h-4 rounded border-white/20 bg-white/5 text-indigo-600 focus:ring-indigo-500"
          />
        </div>

        <div className="flex justify-end pt-2">
          <Button type="submit" variant="primary" size="md" isLoading={isSavingPrefs}>
            Save Preferences
          </Button>
        </div>
      </form>
    </div>
  );
}
