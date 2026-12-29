import React from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render } from '@testing-library/react';
import { PreferencesSection } from '../components/settings/PreferencesSection';
import { GeminiKeySection } from '../components/settings/GeminiKeySection';
import { PushNotificationsSection } from '../components/settings/PushNotificationsSection';
import { DataExportSection } from '../components/settings/DataExportSection';

afterEach(cleanup);

describe('Settings sections', () => {
  it('renders PreferencesSection and submits updates', () => {
    const onSubmit = vi.fn((e: React.FormEvent) => e.preventDefault());
    const setCurrency = vi.fn();
    const { getByRole, getByText } = render(
      <PreferencesSection
        currency="INR"
        setCurrency={setCurrency}
        reminderDays={3}
        setReminderDays={vi.fn()}
        notificationsEnabled
        setNotificationsEnabled={vi.fn()}
        isSavingPrefs={false}
        prefsSuccess
        prefsError={null}
        onSubmit={onSubmit}
      />,
    );

    expect(getByText('Saved!')).toBeTruthy();
    fireEvent.click(getByRole('button', { name: 'Save Preferences' }));
    expect(onSubmit).toHaveBeenCalledTimes(1);
  });

  it('shows quota status, custom key active badge, and removal button in GeminiKeySection', () => {
    const onRemove = vi.fn();
    const { getByText, getByRole, rerender } = render(
      <GeminiKeySection
        hasOwnKey={false}
        aiImportsUsed={3}
        geminiKeyInput=""
        setGeminiKeyInput={vi.fn()}
        isSavingKey={false}
        keySuccess={null}
        keyError="Please enter a valid Gemini API key."
        onSaveKey={vi.fn((e) => e.preventDefault())}
        onRemoveKey={onRemove}
      />,
    );
    expect(getByText('Free Tier (7/10 free)')).toBeTruthy();
    expect(getByRole('alert').textContent).toContain('valid Gemini API key');

    rerender(
      <GeminiKeySection
        hasOwnKey
        aiImportsUsed={0}
        geminiKeyInput=""
        setGeminiKeyInput={vi.fn()}
        isSavingKey={false}
        keySuccess="Saved"
        keyError={null}
        onSaveKey={vi.fn()}
        onRemoveKey={onRemove}
      />,
    );
    expect(getByText('Custom Key Active')).toBeTruthy();
    fireEvent.click(getByRole('button', { name: 'Remove Key' }));
    expect(onRemove).toHaveBeenCalledTimes(1);
  });

  it('renders PushNotificationsSection states and toggles', () => {
    const onToggle = vi.fn();
    const { getByText, getByRole, rerender } = render(
      <PushNotificationsSection
        pushPermission="denied"
        isPushSubscribed={false}
        isPushLoading={false}
        pushMessage={{ type: 'error', text: 'Permission denied' }}
        onTogglePush={onToggle}
      />,
    );
    expect(getByText('Blocked in Browser')).toBeTruthy();
    expect(getByRole('status').textContent).toContain('Permission denied');

    rerender(
      <PushNotificationsSection
        pushPermission="granted"
        isPushSubscribed
        isPushLoading={false}
        pushMessage={null}
        onTogglePush={onToggle}
      />,
    );
    expect(getByText('Subscribed')).toBeTruthy();
    fireEvent.click(getByRole('button', { name: 'Disable Push Alerts' }));
    expect(onToggle).toHaveBeenCalledTimes(1);
  });

  it('triggers export callbacks and displays errors in DataExportSection', () => {
    const onJson = vi.fn();
    const onCsv = vi.fn();
    const onPdf = vi.fn();
    const { getByRole } = render(
      <DataExportSection
        isExportingPdf={false}
        exportError="No subscriptions to export."
        onExportJson={onJson}
        onExportCsv={onCsv}
        onExportPdf={onPdf}
      />,
    );
    expect(getByRole('alert').textContent).toContain('No subscriptions');
    fireEvent.click(getByRole('button', { name: 'Export as JSON' }));
    fireEvent.click(getByRole('button', { name: 'Export as CSV Spreadsheet' }));
    fireEvent.click(getByRole('button', { name: 'Export as PDF Statement' }));
    expect(onJson).toHaveBeenCalledTimes(1);
    expect(onCsv).toHaveBeenCalledTimes(1);
    expect(onPdf).toHaveBeenCalledTimes(1);
  });
});
