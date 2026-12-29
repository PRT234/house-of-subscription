import { defineConfig } from '@playwright/test';

const python =
  process.env.HOS_PYTHON ||
  (process.platform === 'win32'
    ? '..\\backend\\.venv\\Scripts\\python.exe'
    : '../backend/.venv/bin/python');

export default defineConfig({
  testDir: './e2e',
  workers: 1,
  use: { baseURL: 'http://127.0.0.1:3100', trace: 'retain-on-failure' },
  webServer: [
    {
      command: `${python} ../scripts/e2e_server.py`,
      url: 'http://127.0.0.1:8100/api/health',
      timeout: 60000,
      reuseExistingServer: !process.env.CI,
    },
    {
      command: 'npx next dev --hostname 127.0.0.1 --port 3100',
      url: 'http://127.0.0.1:3100',
      timeout: 120000,
      reuseExistingServer: !process.env.CI,
      env: { NEXT_PUBLIC_API_URL: 'http://127.0.0.1:8100' },
    },
  ],
});
