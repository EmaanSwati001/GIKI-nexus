import { test, expect } from '@playwright/test';
import type { APIRequestContext, Page } from '@playwright/test';

const API = '/api/v1/teammates';

async function createProfileViaApi(request: APIRequestContext, name: string) {
  const res = await request.post(`${API}/profiles`, {
    data: {
      display_name: name,
      email: `${name.toLowerCase().replace(/\s+/g, '.')}.${Date.now()}@giki.edu.pk`,
      programme: 'BS Computer Science',
      academic_year: 3,
      technical_skills: ['Python', 'React'],
    },
  });
  expect(res.status()).toBe(201);
  return (await res.json()) as { id: string; ownership_key: string };
}

/** Fill the Create Profile form in the UI; returns the new profile ID. */
async function createProfileViaUi(page: Page, name: string): Promise<string> {
  await page.goto('/profiles/new');
  await page.getByPlaceholder('e.g. Sarah Khan').fill(name);
  await page.getByPlaceholder('name@example.com or user@giki.edu.pk').fill(`owner.${Date.now()}@giki.edu.pk`);
  await page.getByPlaceholder('Python, PyTorch, React, Embedded C, ROS2, Figma...').fill('Python, ROS2');
  await page.getByRole('button', { name: 'Publish Profile' }).click();
  await expect(page.getByText('Profile Created!')).toBeVisible();
  const href = await page.getByRole('link', { name: 'View Your Profile' }).getAttribute('href');
  const id = href?.split('/').pop()?.trim();
  expect(id).toMatch(/^std_/);
  return id!;
}

test.describe('Teammate Finder', () => {
  test('full flow: profile, project, apply, approve, notifications, remove member', async ({ page, request }) => {
    // 1. Owner creates a profile in the UI (key is silently saved in this browser)
    const ownerId = await createProfileViaUi(page, 'E2E Owner');

    // 2. Owner posts a project; the saved profile is selected automatically without key prompts
    await page.goto('/projects/new');
    await expect(page.locator('input[type=password]')).toHaveCount(0);
    await expect(page.getByLabel('Publishing profile')).toHaveValue(ownerId);
    await page.getByPlaceholder('e.g. Autonomous Campus Delivery Rover').fill('E2E Rover Project');
    await page
      .getByPlaceholder('Describe the problem, technologies used, planned milestones, and what your team aims to achieve...')
      .fill('A project created by the browser test suite.');
    await page.getByRole('button', { name: 'Publish Project' }).click();
    await expect(page.getByText('Project Published!')).toBeVisible();
    const projHref = await page.getByRole('link', { name: 'View Project Workspace' }).getAttribute('href');
    const projectId = projHref!.split('/').pop()!.trim();

    // 3. Another student applies (with their own profile key)
    const applicant = await createProfileViaApi(request, 'E2E Applicant');
    const apply = await request.post(`${API}/projects/${projectId}/interest`, {
      data: { profile_id: applicant.id, proposed_role: 'Developer' },
      headers: { 'X-Ownership-Key': applicant.ownership_key },
    });
    expect(apply.status()).toBe(201);

    // ...but nobody can apply on the applicant's behalf
    const spoof = await request.post(`${API}/projects/${projectId}/interest`, {
      data: { profile_id: applicant.id },
    });
    expect(spoof.status()).toBe(403);

    // 4. Owner sees the request in My Space notifications
    await page.goto('/my-space');
    await page.getByRole('button', { name: /Notifications/ }).click();
    await expect(page.getByTestId('notification-item').first()).toContainText('E2E Applicant wants to join');

    // 5. Owner approves from the project page (saved project key → owner workspace)
    await page.goto(`/projects/${projectId}`);
    await page.getByRole('button', { name: 'Approve' }).click();
    await expect(page.getByText('E2E Applicant').first()).toBeVisible();

    // 6. Owner removes the new member from the roster
    page.once('dialog', (d) => d.accept());
    await page.getByRole('button', { name: 'Remove E2E Applicant' }).click();
    await expect(page.getByRole('button', { name: 'Remove E2E Applicant' })).toHaveCount(0);

    // Applicant was told
    const inbox = await request.get(`${API}/profiles/${applicant.id}/notifications`, {
      headers: { 'X-Ownership-Key': applicant.ownership_key },
    });
    const kinds = (await inbox.json()).items.map((n: { kind: string }) => n.kind);
    expect(kinds).toEqual(expect.arrayContaining(['INTEREST_APPROVED', 'MEMBER_REMOVED']));
  });

  test('applicant can withdraw a pending request from their profile page', async ({ page, request }) => {
    const owner = await createProfileViaApi(request, 'Withdraw Owner');
    const proj = await (
      await request.post(`${API}/projects`, {
        data: { owner_id: owner.id, title: 'Withdraw Test', description: 'Testing withdrawals end to end.' },
        headers: { 'X-Ownership-Key': owner.ownership_key },
      })
    ).json();
    const applicant = await createProfileViaApi(request, 'Withdraw Applicant');
    await request.post(`${API}/projects/${proj.id}/interest`, {
      data: { profile_id: applicant.id },
      headers: { 'X-Ownership-Key': applicant.ownership_key },
    });

    // Applicant's key saved in this browser, as the app does after creating a profile
    await page.goto('/');
    await page.evaluate(
      ([id, key]) =>
        localStorage.setItem(
          'giki_nexus_keys',
          JSON.stringify([{ entityId: id, entityType: 'profile', title: 'Withdraw Applicant', key, createdAt: new Date().toISOString() }])
        ),
      [applicant.id, applicant.ownership_key]
    );
    await page.goto(`/profiles/${applicant.id}`);
    page.once('dialog', (d) => d.accept());
    await page.getByRole('button', { name: 'Withdraw' }).click();
    await expect(page.getByText('WITHDRAWN')).toBeVisible();
  });

  test('keys saved by the old /dashboard format still work in the React app', async ({ page, request }) => {
    const prof = await createProfileViaApi(request, 'Legacy Key');
    await page.goto('/');
    await page.evaluate(
      ([id, key]) =>
        localStorage.setItem('giki_nexus_keys', JSON.stringify({ profiles: [{ id, key, label: 'Legacy Key' }] })),
      [prof.id, prof.ownership_key]
    );
    await page.goto(`/profiles/${prof.id}`);
    await expect(page.getByRole('button', { name: 'Edit Profile' })).toBeVisible();
  });
});
