import React from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react';
import { autoMatchColumns, normalizeAiRows, normalizeCsvRows } from '../lib/importUtils';
import { CsvImportPanel } from '../components/import/CsvImportPanel';

afterEach(cleanup);

describe('importUtils', () => {
  it('auto-matches common CSV column names', () => {
    const mapping = autoMatchColumns(['Merchant Name', 'Total Cost', 'Currency', 'Billing Cycle', 'Next Renewal', 'Category']);
    expect(mapping).toEqual({
      name: 'Merchant Name',
      amount: 'Total Cost',
      currency: 'Currency',
      frequency: 'Billing Cycle',
      date: 'Next Renewal',
      category: 'Category',
    });
  });

  it('normalizes CSV rows and filters out zero/invalid amounts', () => {
    const rows = normalizeCsvRows(
      [
        { Service: 'Netflix', Cost: '₹649.00', Cycle: 'monthly', Date: '2026-07-01', Cat: 'entertainment' },
        { Service: 'Empty', Cost: '0', Cycle: 'yearly', Date: 'bad-date', Cat: 'unknown' },
      ],
      { name: 'Service', amount: 'Cost', currency: '', frequency: 'Cycle', date: 'Date', category: 'Cat' },
      'INR',
      '2026-06-01',
    );
    expect(rows).toHaveLength(1);
    expect(rows[0]).toMatchObject({
      selected: true,
      name: 'Netflix',
      amount: 649,
      currency: 'INR',
      billing_frequency: 'monthly',
      next_renewal_date: '2026-07-01',
      category: 'entertainment',
    });
  });

  it('normalizes AI extracted rows safely', () => {
    const rows = normalizeAiRows([{ merchant: 'Spotify', amount: -119, currency: 'inr', frequency_guess: 'unknown' }], '2026-06-01');
    expect(rows[0]).toMatchObject({
      name: 'Spotify',
      amount: 119,
      currency: 'INR',
      billing_frequency: 'monthly',
      next_renewal_date: '2026-06-01',
    });
  });
});

describe('CsvImportPanel', () => {
  it('parses uploaded CSV, validates mapping, and renders preview rows', async () => {
    const onImportRows = vi.fn();
    const { container, getByText, getByRole } = render(
      <CsvImportPanel
        defaultCurrency="INR"
        isImporting={false}
        importProgress={0}
        onImportRows={onImportRows}
        onStartNewFile={vi.fn()}
      />,
    );

    const fileInput = container.querySelector('input[type="file"]') as HTMLInputElement;
    const csv = new File(['Service,Cost,Cycle\nFigma,1200,monthly'], 'subs.csv', { type: 'text/csv' });
    fireEvent.change(fileInput, { target: { files: [csv] } });

    await waitFor(() => expect(getByText('Map Columns')).toBeTruthy());

    // Clear required Name mapping to trigger validation error
    const selects = container.querySelectorAll('select');
    fireEvent.change(selects[0], { target: { value: '' } });
    fireEvent.click(getByRole('button', { name: /Confirm Mapping/i }));
    expect(getByRole('alert').textContent).toContain('Name and Amount');

    // Restore mapping and confirm
    fireEvent.change(selects[0], { target: { value: 'Service' } });
    fireEvent.click(getByRole('button', { name: /Confirm Mapping/i }));
    await waitFor(() => expect(getByText('Verify Subscriptions (1 selected)')).toBeTruthy());

    fireEvent.click(getByRole('button', { name: 'Import Selected (1)' }));
    expect(onImportRows).toHaveBeenCalledTimes(1);
  });
});
