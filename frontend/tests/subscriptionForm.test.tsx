import React from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react';
import { SubscriptionForm } from '../components/subscriptions/SubscriptionForm';

afterEach(cleanup);

describe('SubscriptionForm', () => {
  it('validates empty fields, prevents over-splitting, and submits valid payload', async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    const onClose = vi.fn();
    const { getByPlaceholderText, getByRole, getByText } = render(
      <SubscriptionForm isOpen onClose={onClose} onSubmit={onSubmit} />,
    );

    // Quick suggestion fills service details
    fireEvent.click(getByRole('button', { name: 'Netflix' }));
    expect((getByPlaceholderText('e.g. Netflix, Spotify, AWS') as HTMLInputElement).value).toBe('Netflix');

    // Invalid amount rejected
    fireEvent.change(getByPlaceholderText('649.00'), { target: { value: '0' } });
    fireEvent.click(getByRole('button', { name: 'Add Subscription' }));
    expect(getByText(/valid amount greater than 0/i)).toBeTruthy();
    expect(onSubmit).not.toHaveBeenCalled();

    // Set amount and add an over-split participant
    fireEvent.change(getByPlaceholderText('649.00'), { target: { value: '500' } });
    fireEvent.click(getByRole('button', { name: /Add Person/i }));
    fireEvent.change(getByPlaceholderText('Person name (e.g. Alice)'), { target: { value: 'Alex' } });
    fireEvent.change(getByPlaceholderText('0.00'), { target: { value: '600' } });
    fireEvent.click(getByRole('button', { name: 'Add Subscription' }));
    expect(getByText(/cannot exceed subscription amount/i)).toBeTruthy();
    expect(onSubmit).not.toHaveBeenCalled();

    // Fix split amount and submit
    fireEvent.change(getByPlaceholderText('0.00'), { target: { value: '200' } });
    fireEvent.click(getByRole('button', { name: 'Add Subscription' }));

    await waitFor(() => expect(onSubmit).toHaveBeenCalledTimes(1));
    expect(onSubmit.mock.calls[0][0]).toMatchObject({
      name: 'Netflix',
      amount: 500,
      shares: [{ shared_with_name: 'Alex', share_amount: 200 }],
    });
  });
});
