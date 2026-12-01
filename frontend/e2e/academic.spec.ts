import { test, expect } from '@playwright/test';

test.describe('Academic discovery', () => {
  test('home page loads and the backend is healthy', async ({ page, request }) => {
    const health = await (await request.get('/health')).json();
    expect(health.status).toBe('healthy');
    expect(health.entity_counts.courses).toBeGreaterThan(600);

    await page.goto('/');
    await expect(page).toHaveTitle(/GIKI Nexus/);
    await expect(page.getByRole('link', { name: 'Courses' }).first()).toBeVisible();
  });

  test('course page shows its prerequisite', async ({ page }) => {
    await page.goto('/courses/CS222');
    await expect(page.getByText('Data Structures', { exact: false }).first()).toBeVisible();
    await expect(page.getByText('CS112').first()).toBeVisible();
  });

  test('sign-in button is hidden when sign-in is not configured', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByTestId('giki-signin-button')).toHaveCount(0);
  });

  test('assistant answers a prerequisite question from the dataset', async ({ request }) => {
    const res = await request.post('/api/v1/assistant/ask', {
      data: { question: 'What are the prerequisites for CS222?' },
    });
    expect(res.ok()).toBeTruthy();
    const body = await res.json();
    expect(body.verified_facts[0]).toContain('Prerequisites for CS222');
    expect(body.verified_facts[0]).toContain('CS112');
  });
});
