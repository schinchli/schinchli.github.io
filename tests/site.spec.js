const { test, expect } = require('@playwright/test');

test('page loads clean with key content', async ({ page }) => {
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => m.type() === 'error' && errors.push(m.text()));
  await page.goto('/');
  await expect(page).toHaveTitle(/Shashank Chinchli/);
  await expect(page.locator('h1')).toContainText('production architecture');
  await expect(page.locator('.hero-name')).toHaveText('Shashank Chinchli');
  await expect(page.locator('.hero-title')).toContainText('GitLab');
  await expect(page.locator('#expertise')).toContainText('Technical GTM');
  for (const id of ['#writing', '#talks', '#videos', '#open-source', '#community']) {
    await expect(page.locator(`${id} .hc`).first()).toBeVisible();
  }
  expect(errors).toEqual([]);
});

test('every contribution card shows its image on the left of the title', async ({ page }) => {
  await page.goto('/');
  const cards = page.locator('.hc:visible');
  expect(await cards.count()).toBeGreaterThan(10);
  const [img, title] = await Promise.all([cards.first().locator('img').first().boundingBox(), cards.first().locator('h3').boundingBox()]);
  expect(img.x).toBeLessThan(title.x);
  expect(await page.locator('.hc img:not([alt]), .hc img[alt=""]').count()).toBe(0);
});

test('every page link opens in a new tab and YouTube and Instagram are linked', async ({ page }) => {
  for (const path of ['/', '/blog/']) {
    await page.goto(path);
    const sameTab = await page.$$eval('a[href]', a => a.filter(x => !x.getAttribute('href').startsWith('#') && !x.getAttribute('href').startsWith('mailto:') && (x.target !== '_blank' || !/noopener/.test(x.rel))).map(x => x.getAttribute('href')));
    expect(sameTab, path).toEqual([]);
  }
  await page.goto('/');
  await expect(page.locator('a[href="https://www.youtube.com/@mr.cloudarchitect"]').first()).toBeAttached();
  await expect(page.locator('a[href="https://www.instagram.com/mrcloudar/"]').first()).toBeAttached();
  const ld = JSON.parse(await page.locator('script[type="application/ld+json"]').first().textContent());
  const person = ld['@graph'].find(x => x['@type'] === 'Person');
  expect(person.sameAs).toEqual(expect.arrayContaining(['https://www.youtube.com/@mr.cloudarchitect', 'https://www.instagram.com/mrcloudar/']));
});

test('topic chips and search filter the contributions', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Cloud security', exact: true }).click();
  await expect(page.locator('#filter-status')).toContainText('Cloud security');
  await page.locator('#q').fill('Indore');
  await expect(page.locator('#filter-status')).toContainText('Indore');
  expect(await page.locator('.hc:visible').count()).toBeGreaterThan(0);
});

test('2026 recap lists only in-person talks', async ({ page }) => {
  const records = require('../data/aws-contributions.json').records.filter(r => r.tab === 'speaking' && r.date.startsWith('2026') && !r.location.startsWith('Online'));
  await page.goto('/');
  await expect(page.locator('#speaking .yr-card')).toHaveCount(records.length);
  await expect(page.locator('#h-talks-2026')).toContainText(String(records.length));
  await expect(page.locator('#speaking .yr-grid')).not.toContainText(/SAA-C03|Online/);
  for (const img of await page.locator('#speaking img').all()) {
    await img.scrollIntoViewIfNeeded();
    await expect(img).toHaveJSProperty('complete', true);
    expect(await img.evaluate(i => i.naturalWidth)).toBeGreaterThan(0);
  }
});

test('no horizontal overflow', async ({ page }) => {
  await page.goto('/');
  const over = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  expect(over).toBeLessThanOrEqual(0);
});

test('Jeff Barr photo links to Instagram post', async ({ page }) => {
  await page.goto('/community/');
  await expect(page.locator('a[href="https://www.instagram.com/p/DcFel3WNhsY/"]').first()).toBeAttached();
});

test('SEO metadata and JSON-LD', async ({ page }) => {
  await page.goto('/');
  const desc = await page.locator('meta[name=description]').getAttribute('content');
  expect(desc.length).toBeLessThanOrEqual(210);
  await expect(page.locator('link[rel=canonical]')).toHaveAttribute('href', /schinchli\.github\.io/);
  await expect(page.locator('meta[property="og:image"]')).toBeAttached();
  const ld = JSON.parse(await page.locator('script[type="application/ld+json"]').first().textContent());
  expect(JSON.stringify(ld)).toContain('Person');
});

test('portfolio keeps experience, mentoring and speaking, and leaves the rest to other pages', async ({ page }) => {
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.goto('/portfolio/');
  await expect(page.locator('main > section')).toHaveCount(5);
  await expect(page.locator('#experience')).toContainText('Solutions Architect (GTM), AWS');
  await expect(page.locator('#also')).toBeVisible();
  for (const h of await page.$$eval('a[href^="#"]', a => a.map(x => x.getAttribute('href')))) expect(await page.locator(h).count(), h).toBe(1);
  expect(errors).toEqual([]);
});

test('homepage shows each talk once and search reaches the recap', async ({ page }) => {
  await page.goto('/');
  const recap = await page.locator('#speaking .yr-title').allTextContents();
  const cards = await page.locator('#talks .hc h3').allTextContents();
  expect(cards.filter(t => recap.includes(t))).toEqual([]);
  await page.locator('#q').fill('Orbit');
  await expect(page.locator('#speaking .yr-card:visible')).toHaveCount(1);
});

test('AWS showcase is reachable and separates merged contributions', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('footer a[href="/community/?view=aws"]')).toBeAttached();
  await page.goto('/community/');
  await expect(page.locator('h1')).toContainText('Community by community');
  await page.getByRole('tab', { name: /Code contributions/ }).click();
  await expect(page.locator('#code')).toBeVisible();
  await expect(page.locator('#speaking-history')).toBeHidden();
  await expect(page.locator('#year-2026')).toContainText('SAA-C03');
  await expect(page.locator('.status.merged')).toHaveCount(7);
  await expect(page.locator('.status.open')).toHaveCount(0);
  await page.getByRole('tab', { name: /Speaking & workshops/ }).click();
  await page.locator('#host-filter').selectOption('AWS User Group Indore');
  await expect(page.locator('.host-group:visible .timeline-entry')).toHaveCount(5);
  await expect(page.locator('#speaking-history').getByRole('status')).toContainText('AWS User Group Indore');
});

test('AWS only filter hides other ecosystems and the old AWS address leads to it', async ({ page }) => {
  await page.goto('/community/');
  const other = page.locator('.timeline-entry:not([data-ecosystems~="aws"])');
  const aws = page.getByRole('button', { name: /AWS only/ });
  const total = Number(await page.locator('#tab-speaking span').textContent());
  await expect(other).toHaveCount(1);
  await expect(other).toBeVisible();
  await aws.click();
  await expect(aws).toHaveAttribute('aria-pressed', 'true');
  await expect(page).toHaveURL(/\?view=aws$/);
  await expect(other).toBeHidden();
  await expect(page.locator('#tab-speaking span')).toHaveText(String(total - 1));
  await page.locator('#speaking-history [data-reset-filters]').click();
  await expect(other).toBeHidden();
  await page.getByRole('button', { name: /All activities/ }).click();
  await expect(other).toBeVisible();
  await expect(page).toHaveURL(/\/community\/$/);
  await page.goto('/aws-community/#code');
  await expect(page).toHaveURL(/\/community\/\?view=aws#code$/);
  await expect(page.locator('#code')).toBeVisible();
  await expect(aws).toHaveAttribute('aria-pressed', 'true');
  await expect(page.locator('link[rel=canonical]')).toHaveAttribute('href', 'https://schinchli.github.io/community/');
});

test('blog search, topics and original articles work', async ({ page }) => {
  await page.goto('/blog/');
  await page.getByRole('searchbox', { name: 'Search articles' }).fill('Indore');
  await expect(page.getByRole('status')).toHaveText('1 article');
  await page.getByRole('searchbox', { name: 'Search articles' }).fill('');
  await page.getByLabel('Topic', { exact: true }).selectOption('Security');
  await expect(page.getByRole('status')).toHaveText('3 articles');
  await page.getByLabel('Topic', { exact: true }).selectOption('');
  await expect(page.getByRole('link', { name: 'Study AWS architecture with the Indore community', exact: true })).toHaveAttribute('href', '/blog/aws-architecture-indore/');
  await expect(page.locator('.blog-entry').first().locator('.blog-media img')).toBeVisible();
  await page.goto('/blog/aws-architecture-indore/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Indore');
});

test('static files and internal links resolve', async ({ page, request }) => {
  for (const p of ['/sitemap.xml', '/robots.txt', '/llms.txt', '/favicon.svg', '/img/og.jpg']) {
    expect((await request.get(p)).status(), p).toBe(200);
  }
  await page.goto('/');
  const ids = await page.$$eval('a[href^="#"]', a => a.map(x => x.getAttribute('href')).filter(h => h.length > 1));
  for (const h of new Set(ids)) expect(await page.locator(h).count(), h).toBeGreaterThan(0);
});

test('hero shows the Golden Jacket persona, AWS badges and no résumé', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('.hero .lede')).toContainText('AWS Golden Jacket');
  await expect(page.locator('#h-credentials')).toHaveText('14 AWS certifications earned · AWS Golden Jacket holder');
  await expect(page.locator('.cert-wall img')).toHaveCount(14);
  await expect(page.locator('#follow a[rel~="me"]')).toHaveCount(8);
  await expect(page.locator('.topnav-follow')).toHaveAttribute('href', '#follow');
  await expect(page.locator('a[href*="resume"]')).toHaveCount(0);
  await expect(page.locator('footer')).toContainText('Views are my own and not of my employer');
});

test('videos: long videos first, Shorts in their own tab', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('#vt-long')).toHaveAttribute('aria-selected', 'true');
  await expect(page.locator('#vp-long .hc')).not.toHaveCount(0);
  await expect(page.locator('#vp-shorts')).toBeHidden();
  await page.locator('#vt-shorts').click();
  await expect(page.locator('#vp-shorts')).toBeVisible();
  await expect(page.locator('#vp-long')).toBeHidden();
});

test('unlisted AWS Community Builder page shows banners and hours and stays out of search', async ({ page }) => {
  await page.goto('/aws-community-builder/');
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
  await expect(page.locator('.log-gallery img')).toHaveCount(8);
  await expect(page.locator('.log-row').first()).toBeVisible();
  await expect(page.locator('footer')).toContainText('Views are my own and not of my employer');
});

test('every page has one h1, no skipped heading level, described images and no em dash', async ({ page }) => {
  for (const path of ['/', '/about/', '/portfolio/', '/community/', '/blog/', '/blog/aws-architecture-indore/', '/blog/aws-solutions-architect-learning-path/', '/writing/reliable-ai-tools/', '/aws-sow-validator/', '/calendar-agent/', '/aws-community-builder/']) {
    await page.goto(path);
    const levels = await page.$$eval('h1,h2,h3,h4,h5,h6', a => a.map(h => Number(h.tagName[1])));
    expect(levels.filter(l => l === 1), path).toHaveLength(1);
    expect(levels.filter((l, i) => i && l > levels[i - 1] + 1), path).toEqual([]);
    expect(await page.$$eval('img', a => a.filter(i => !i.alt.trim()).map(i => i.src)), path).toEqual([]);
    expect(await page.evaluate(() => document.title + document.body.textContent), path).not.toContain('\u2014');
  }
});

test('recognition explains and links each AWS program, and the page ends with one ask', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('#recognition h3 a')).toHaveCount(3);
  for (const u of ['https://builder.aws.com/community/community-builders', 'https://builder.aws.com/community/user-groups']) await expect(page.locator(`#recognition h3 a[href="${u}"]`)).toHaveCount(1);
  await expect(page.locator('#contact .btn')).toHaveCount(1);
});

test('2026 recap runs newest first', async ({ page }) => {
  await page.goto('/');
  const dates = await page.locator('#speaking time').evaluateAll(ts => ts.map(t => t.getAttribute('datetime')));
  expect(dates.length).toBeGreaterThan(1);
  expect(dates).toEqual([...dates].sort().reverse());
});
