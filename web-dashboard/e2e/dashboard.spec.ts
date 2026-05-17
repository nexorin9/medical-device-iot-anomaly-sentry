import { test, expect } from '@playwright/test';

test.describe('Device Dashboard', () => {
  test('device dashboard page loads', async ({ page }) => {
    await page.goto('/');

    // Wait for the dashboard to load
    await page.waitForSelector('.device-dashboard', { timeout: 10000 });

    // Check header exists
    const header = page.locator('.dashboard-header h2');
    await expect(header).toHaveText('设备态势');
  });

  test('shows loading state initially', async ({ page }) => {
    await page.goto('/');

    const loading = page.locator('.dashboard-loading');
    await expect(loading).toBeVisible({ timeout: 5000 });
  });
});

test.describe('Alert History', () => {
  test('alert history page loads', async ({ page }) => {
    await page.goto('/');

    // Navigate to alerts tab by clicking sidebar
    await page.click('text=告警历史');

    await page.waitForSelector('.alert-history', { timeout: 10000 });

    const header = page.locator('.alert-header h2');
    await expect(header).toHaveText('告警历史');
  });

  test('export button exists', async ({ page }) => {
    await page.goto('/');

    // Navigate to alerts tab
    await page.click('text=告警历史');

    await page.waitForSelector('.alert-history', { timeout: 10000 });

    const exportBtn = page.locator('.export-btn');
    await expect(exportBtn).toBeVisible();
  });
});