import { describe, it, expect } from 'vitest';
import { monthlyCost, annualizeCost, getNextRenewal } from '../lib/utils/dateHelpers';
describe('billing', () => {
  it.each([['monthly',120],['quarterly',40],['yearly',10]])('normalizes %s', (cycle, expected) => {
    expect(monthlyCost(120, cycle)).toBe(expected);
    expect(annualizeCost(120, cycle)).toBe(expected * 12);
  });
  it('clamps month-end renewal to February', () => {
    const result = getNextRenewal(new Date(2024,0,31), 'monthly');
    expect(result.getMonth()).toBe(1);
    expect(result.getDate()).toBe(29);
  });
});
