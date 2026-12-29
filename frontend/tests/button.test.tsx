import React from 'react';
import { it, expect, vi } from 'vitest';
import { render, fireEvent, cleanup } from '@testing-library/react';
import { Button } from '../components/ui/Button';
it('prevents repeated submission while loading', () => {
  const click = vi.fn();
  const { getByRole } = render(<Button isLoading onClick={click}>Save</Button>);
  fireEvent.click(getByRole('button'));
  expect(click).not.toHaveBeenCalled();
  cleanup();
});
