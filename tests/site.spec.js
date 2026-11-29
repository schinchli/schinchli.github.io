const { test, expect } = require('@playwright/test');

test('page loads clean with key content', async ({ page }) => {
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => m.type() === 'error' && errors.push(m.text()));
  await page.goto('/');
  await expect(page).toHaveTitle(/Shashank Chinchli/);
  await expect(page.locator('h1')).toContainText('Shashank Chinchli');
  await expect(page.locator('.role-line')).toContainText('GitLab');
  await expect(page.locator('.hero-summary')).toContainText('cloud architectures');
  await expect(page.locator('#architecture')).toContainText('Solutions engineering');
  await expect(page.locator('.contribution-grid a')).toHaveCount(6);
  expect(errors).toEqual([]);
});

test('no horizontal overflow', async ({ page }) => {
  await page.goto('/');
  const over = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  expect(over).toBeLessThanOrEqual(0);
});

test('Jeff Barr photo links to Instagram post', async ({ page }) => {
  await page.goto('/aws-community/');
  await expect(page.locator('a[href="https://www.instagram.com/p/DcFel3WNhsY/"]').first()).toBeAttached();
});

test('SEO metadata and JSON-LD', async ({ page }) => {
  await page.goto('/');
  const desc = await page.locator('meta[name=description]').getAttribute('content');
  expect(desc.length).toBeLessThanOrEqual(160);
  await expect(page.locator('link[rel=canonical]')).toHaveAttribute('href', /schinchli\.github\.io/);
  await expect(page.locator('meta[property="og:image"]')).toBeAttached();
  const ld = JSON.parse(await page.locator('script[type="application/ld+json"]').first().textContent());
  expect(JSON.stringify(ld)).toContain('Person');
});

test('mentoring proof and content tabs work', async ({ page }) => {
  await page.goto('/portfolio/');
  await expect(page.locator('.intro.proof')).toContainText('1,000+');
  const tab = page.getByRole('tab', { name: /videos/i });
  await tab.scrollIntoViewIfNeeded();
  await tab.click();
  await expect(tab).toHaveAttribute('aria-selected', 'true');
});

test('AWS showcase is reachable and separates merged contributions', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('navigation', { name: 'Primary' }).getByRole('link', { name: 'AWS contributions', exact: true }).click();
  await expect(page).toHaveURL(/\/aws-community\/$/);
  await expect(page.locator('h1')).toContainText('Year by year');
  await page.getByRole('tab', { name: /Code contributions/ }).click();
  await expect(page.locator('#code')).toBeVisible();
  await expect(page.locator('#speaking-history')).toBeHidden();
  await expect(page.locator('#year-2026')).toContainText('SAA-C03');
  await expect(page.locator('.status.merged')).toHaveCount(5);
  await expect(page.locator('.status.open')).toHaveCount(8);
  await page.getByRole('tab', { name: /Speaking & workshops/ }).click();
  await page.locator('#host-filter').selectOption('AWS User Group Indore');
  await expect(page.locator('.host-group:visible .timeline-entry')).toHaveCount(3);
  await expect(page.locator('#speaking-history').getByRole('status')).toContainText('AWS User Group Indore');
});

test('blog search, topics and original articles work', async ({ page }) => {
  await page.goto('/blog/');
  await page.getByRole('searchbox', { name: 'Search articles' }).fill('Indore');
  await expect(page.getByRole('status')).toHaveText('1 article');
  await page.getByRole('searchbox', { name: 'Search articles' }).fill('');
  await page.getByLabel('Topic', { exact: true }).selectOption('Security');
  await expect(page.getByRole('status')).toHaveText('3 articles');
  await page.getByLabel('Topic', { exact: true }).selectOption('');
  await page.getByRole('link', { name: 'Study AWS architecture with the Indore community', exact: true }).click();
  await expect(page).toHaveURL(/\/blog\/aws-architecture-indore\/$/);
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Indore');
});

test('static files and internal links resolve', async ({ page, request }) => {
  for (const p of ['/resume.pdf', '/sitemap.xml', '/robots.txt', '/llms.txt', '/favicon.svg', '/img/og.jpg']) {
    expect((await request.get(p)).status(), p).toBe(200);
  }
  await page.goto('/');
  const ids = await page.$$eval('a[href^="#"]', a => a.map(x => x.getAttribute('href')).filter(h => h.length > 1));
  for (const h of new Set(ids)) expect(await page.locator(h).count(), h).toBeGreaterThan(0);
});
