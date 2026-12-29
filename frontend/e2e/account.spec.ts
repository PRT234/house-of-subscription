import { test, expect } from '@playwright/test';

test('signup, CRUD, CSV import, dashboard reconciliation, login, and account deletion', async ({ page }) => {
  const email = `browser-${Date.now()}@example.test`;
  const password = 'BrowserTestPassword123!';

  // 1. Signup
  await page.goto('/signup');
  await page.getByLabel('Your Name').fill('Browser Test');
  await page.getByLabel('Email Address').fill(email);
  await page.getByLabel('Password (min 8 characters)', { exact: true }).fill(password);
  await page.getByLabel('Confirm Password').fill(password);
  await page.getByRole('button', { name: 'Create Account' }).click();
  await expect(page).toHaveURL(/dashboard/);

  // 2. Create subscription
  await page.goto('/subscriptions');
  await page.getByRole('button', { name: /add/i }).first().click();
  await page.getByPlaceholder('e.g. Netflix, Spotify, AWS').fill('Browser subscription');
  await page.getByPlaceholder('649.00').fill('100');
  await page.getByRole('button', { name: 'Add Subscription', exact: true }).click();
  await expect(page.getByText('Browser subscription', { exact: true })).toBeVisible();

  // 3. Edit subscription amount (100 -> 150)
  await page.getByTitle('Edit Subscription').first().click();
  await page.getByPlaceholder('649.00').fill('150');
  await page.getByRole('button', { name: 'Save Changes', exact: true }).click();
  await expect(page.getByText('₹150')).toBeVisible();

  // 4. CSV import journey (add another 250 INR subscription)
  await page.goto('/import');
  await page.locator('input[type="file"]').setInputFiles({
    name: 'subscriptions.csv',
    mimeType: 'text/csv',
    buffer: Buffer.from('Name,Amount,Currency,Frequency,Category\nCSV Cloud,250,INR,monthly,cloud\n'),
  });
  await page.getByRole('button', { name: /Confirm Mapping/i }).click();
  await page.getByRole('button', { name: 'Import Selected (1)' }).click();
  await expect(page.getByText(/Import Complete!/i)).toBeVisible();

  // 5. Dashboard reconciliation (150 + 250 = 400 INR/month, 4800 INR/year)
  await page.goto('/dashboard');
  await expect(page.getByText('Browser subscription', { exact: true })).toBeVisible();
  await expect(page.getByText('₹400', { exact: true }).first()).toBeVisible();
  await expect(page.getByText('₹4,800', { exact: true }).first()).toBeVisible();

  // 6. Logout and login again
  await page.context().clearCookies();
  await page.evaluate(() => {
    localStorage.clear();
  });
  await page.goto('/login');
  await page.getByLabel('Email Address').fill(email);
  await page.getByLabel('Password').fill(password);
  await page.getByRole('button', { name: 'Sign In' }).click();
  await expect(page).toHaveURL(/dashboard/);

  // 7. Delete account
  await page.goto('/settings/privacy');
  page.on('dialog', (dialog) => dialog.accept());
  await page.getByRole('button', { name: 'Delete My Account' }).click();
  await expect(page).toHaveURL(/login/);
});
