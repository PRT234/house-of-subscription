'use client';

import React from 'react';
import Link from 'next/link';
import { Shield } from 'lucide-react';
import { useAuth } from '@/lib/auth';
import { Button } from '@/components/ui/Button';
import { useSettings } from '@/hooks/useSettings';
import { usePushNotifications } from '@/hooks/usePushNotifications';
import { ProfileSection } from '@/components/settings/ProfileSection';
import { PreferencesSection } from '@/components/settings/PreferencesSection';
import { PushNotificationsSection } from '@/components/settings/PushNotificationsSection';
import { GeminiKeySection } from '@/components/settings/GeminiKeySection';
import { DataExportSection } from '@/components/settings/DataExportSection';

export default function SettingsPage() {
  const { user } = useAuth();
  const {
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
  } = useSettings();

  const { pushPermission, isPushSubscribed, isPushLoading, pushMessage, handleTogglePush } = usePushNotifications();

  return (
    <div className="space-y-8 max-w-4xl">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-black text-white tracking-tight">
            Settings & Preferences
          </h1>
          <p className="text-xs sm:text-sm text-slate-400 mt-1">
            Customize currency displays, alert thresholds, encryption keys, and export your data.
          </p>
        </div>
        <Link href="/settings/privacy">
          <Button variant="secondary" size="md" className="gap-2">
            <Shield className="w-4 h-4" />
            Privacy & Data
          </Button>
        </Link>
      </div>

      {isLoading && (
        <div className="text-xs text-slate-400" role="status">
          Loading preferences...
        </div>
      )}

      <ProfileSection
        displayName={user?.display_name}
        email={user?.email}
        authProvider={user?.auth_provider}
      />

      <PreferencesSection
        currency={currency}
        setCurrency={setCurrency}
        reminderDays={reminderDays}
        setReminderDays={setReminderDays}
        notificationsEnabled={notificationsEnabled}
        setNotificationsEnabled={setNotificationsEnabled}
        isSavingPrefs={isSavingPrefs}
        prefsSuccess={prefsSuccess}
        prefsError={prefsError}
        onSubmit={handleSavePreferences}
      />

      <PushNotificationsSection
        pushPermission={pushPermission}
        isPushSubscribed={isPushSubscribed}
        isPushLoading={isPushLoading}
        pushMessage={pushMessage}
        onTogglePush={handleTogglePush}
      />

      <GeminiKeySection
        hasOwnKey={Boolean(settings?.has_own_key)}
        aiImportsUsed={settings?.ai_imports_used || 0}
        geminiKeyInput={geminiKeyInput}
        setGeminiKeyInput={setGeminiKeyInput}
        isSavingKey={isSavingKey}
        keySuccess={keySuccess}
        keyError={keyError}
        onSaveKey={handleSaveGeminiKey}
        onRemoveKey={handleRemoveGeminiKey}
      />

      <DataExportSection
        isExportingPdf={isExportingPdf}
        exportError={exportError}
        onExportJson={handleExportJson}
        onExportCsv={handleExportCsv}
        onExportPdf={handleExportPdf}
      />
    </div>
  );
}
