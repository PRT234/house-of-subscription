import React from 'react';
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render } from '@testing-library/react';
import { HealthScoreGauge } from '../components/analytics/HealthScoreGauge';
import { formatCurrency } from '../lib/utils/formatCurrency';

afterEach(cleanup);

describe('Analytics & HealthScoreGauge', () => {
  it('renders loading skeleton when loading or data is null', () => {
    const { container } = render(<HealthScoreGauge data={null} isLoading />);
    expect(container.querySelector('.animate-pulse')).toBeTruthy();
  });

  it('renders score, grade, penalty breakdown, and recommendations', () => {
    const { getAllByText, getByText } = render(
      <HealthScoreGauge
        data={{
          score: 75,
          grade: 'Good',
          breakdown: {
            stale_penalty: 10,
            redundancy_penalty: 10,
            trial_penalty: 0,
            creep_penalty: 5,
          },
          action_items: ['Review Spotify renewal', 'Check Entertainment overlap'],
        }}
      />,
    );
    expect(getByText('75')).toBeTruthy();
    expect(getByText('Good')).toBeTruthy();
    expect(getAllByText('-10 pts')).toHaveLength(2);
    expect(getByText('Safe')).toBeTruthy();
    expect(getByText('-5 pts')).toBeTruthy();
    expect(getByText('Review Spotify renewal')).toBeTruthy();
  });

  it('formats multi-currency amounts reliably', () => {
    expect(formatCurrency(1000, 'USD')).toContain('$');
    expect(formatCurrency(1000, 'INR')).toContain('₹');
    expect(formatCurrency(500, 'EUR')).toContain('€');
  });
});
