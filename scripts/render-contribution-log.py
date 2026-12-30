"""Render the unlisted AWS contribution log: banner thumbnails and session hours.

The page is kept out of search engines (noindex), the sitemap and every site
navigation. GitHub Pages is public, so anyone with the address can still open it.
"""
from pathlib import Path
from datetime import date, datetime
from html import escape as esc
import json, re
from source_links import link_sources

ROOT = Path(__file__).resolve().parents[1]
ROUTE = '/aws-community-builder/'
TODAY = date.today()
data = json.loads((ROOT / 'data/aws-contributions.json').read_text())
records = [r for r in data['records'] if 'aws' in r['ecosystems']]

TIME = re.compile(r'(\d{1,2})(?::(\d{2}))?\s*(AM|PM)?\s*[–-]\s*(\d{1,2})(?::(\d{2}))?\s*(AM|PM)', re.I)

def minutes(h, m, meridiem):
    h = int(h) % 12 + (12 if meridiem.upper() == 'PM' else 0)
    return h * 60 + int(m or 0)

def hours(time_text):
    """Session length from a documented time range such as '10:30–11:30 AM IST'."""
    m = TIME.search(time_text or '')
    if not m:
        return None
    sh, sm, smer, eh, em, emer = m.groups()
    end = minutes(eh, em, emer)
    start = minutes(sh, sm, smer or emer)
    if not smer and start > end:          # '11–1 PM' means 11 AM to 1 PM
        start = minutes(sh, sm, 'AM')
    return (end - start) / 60 if end > start else None

def parse_date(d):
    return datetime.strptime(d, {4: '%Y', 7: '%Y-%m', 10: '%Y-%m-%d'}[len(d)]).date()

def date_label(d):
    fmt = {4: '%Y', 7: '%b %Y', 10: '%d %b %Y'}[len(d)]
    return parse_date(d).strftime(fmt).lstrip('0')

def fmt_hours(h):
    return f'{h:g} h' if h is not None else 'Not recorded'

ROLE_LABEL = {'speaking': 'Presenter', 'leadership': 'Organizer', 'code': 'Code contributor', 'resources': 'Author'}

# One row per session: the presenter and organizer records of the same SAA-C03 week merge,
# so their hours are counted once.
rows = {}
for r in records:
    key = (r['date'], r['time']) if r.get('time') else id(r)
    row = rows.setdefault(key, {'records': [], 'date': r['date'], 'hours': hours(r.get('time')), 'time': r.get('time')})
    row['records'].append(r)
rows = sorted(rows.values(), key=lambda row: row['date'], reverse=True)

# Covers already shown on the homepage cards (article heroes, video and pull-request previews).
HOME_CARDS = {}
for m in re.finditer(r'<a class="hc-media" href="([^"]+)"[^>]*><img src="([^"]+)"(?: data-fallback="([^"]+)")? alt="([^"]*)"', (ROOT / 'index.html').read_text()):
    HOME_CARDS.setdefault(m[1], {'src': m[2], 'fallback': m[3], 'alt': m[4]})

def local(url):
    return re.sub(r'^https://schinchli\.github\.io', '', url)

def cover(record):
    urls = [local(u) for u in [record.get('titleUrl')] + [u for u, _ in record['links']] if u]
    for u in urls:
        if u in HOME_CARDS:
            return HOME_CARDS[u]
    for u in urls:
        if (m := re.search(r'youtube\.com/watch\?v=([\w-]{11})', u)):
            return {'src': f'https://i.ytimg.com/vi/{m[1]}/hqdefault.jpg', 'alt': 'Video thumbnail: ' + record['title']}
        if (m := re.search(r'github\.com/([\w.-]+)/([\w.-]+)/(pull|issues)/(\d+)', u)):
            return {'src': f'https://opengraph.githubassets.com/1/{m[1]}/{m[2]}/{m[3]}/{m[4]}', 'alt': 'GitHub preview: ' + record['title']}
    return None

def thumb(row):
    for r in row['records']:
        t = r.get('thumbnail') or (r.get('photos') or [None])[0]
        if t:
            return t
    for r in row['records']:
        t = cover(r)
        if t:
            return t
    return None

def is_upcoming(row):
    return len(row['date']) == 10 and parse_date(row['date']) > TODAY

delivered = [row for row in rows if row['hours'] is not None and not is_upcoming(row)]
scheduled = [row for row in rows if row['hours'] is not None and is_upcoming(row)]
untimed = [row for row in rows if row['hours'] is None]
delivered_h = sum(row['hours'] for row in delivered)
scheduled_h = sum(row['hours'] for row in scheduled)

def render_row(row):
    first = row['records'][0]
    url = first.get('titleUrl') or first['links'][0][0]
    t = thumb(row)
    media = (f'<a class="log-thumb" href="{esc(url, quote=True)}"><img src="{esc(t["src"], quote=True)}"{(' data-fallback="'+esc(t["fallback"],quote=True)+'"') if t.get("fallback") else ''} alt="{esc(t["alt"], quote=True)}" loading="lazy" decoding="async" width="160" height="90"></a>'
             if t else '<span class="log-thumb log-thumb-empty" aria-hidden="true">No banner</span>')
    roles = ' + '.join(sorted(dict.fromkeys(ROLE_LABEL[r['tab']] for r in row['records']), key=list(ROLE_LABEL.values()).index))
    when = date_label(row['date']) + (' · ' + esc(row['time']) if row['time'] else '')
    status = '<span class="log-status">Scheduled</span>' if is_upcoming(row) else ''
    h = fmt_hours(row['hours'])
    cls = 'log-hours' + (' log-hours-none' if row['hours'] is None else '')
    return (f'<li class="log-row">{media}<div class="log-main"><h3><a href="{esc(url, quote=True)}">{esc(first["title"])}</a></h3>'
            f'<p class="log-meta">{when} · {esc(first["host"])} · {roles} {status}</p></div><p class="{cls}">{h}</p></li>')

years = sorted({row['date'][:4] for row in rows}, reverse=True)
log = ''
for y in years:
    yr = [row for row in rows if row['date'].startswith(y)]
    yh = sum(row['hours'] for row in yr if row['hours'] is not None)
    log += (f'<section class="log-year" aria-labelledby="y{y}"><h2 id="y{y}">{y} <span>{len(yr)} contribution{'s' if len(yr) != 1 else ''} · {yh:g} h documented</span></h2>'
            f'<ol class="log-list">{"".join(render_row(row) for row in yr)}</ol></section>')

banners = sorted((ROOT / 'img/events').glob('saa-c03-*.webp'), key=lambda p: (p.stem != 'saa-c03-bootcamp-banner', p.stem))
gallery = ''.join(
    f'<figure><a href="/img/events/{p.name}"><img src="/img/events/{p.name}" alt="SAA-C03 bootcamp banner{"" if "week" not in p.stem else ", Week " + p.stem[-1]}" loading="lazy" decoding="async" width="320" height="168"></a>'
    f'<figcaption>{"Bootcamp overview" if "week" not in p.stem else "Week " + p.stem[-1]}</figcaption></figure>' for p in banners)

desc = 'Unlisted log of AWS Community Builder contributions with banner thumbnails, covers and documented session hours.'
html = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AWS Community Builder contributions | Shashank Chinchli</title><meta name="description" content="{desc}">
<meta name="robots" content="noindex, nofollow, noarchive, nosnippet, noimageindex"><meta name="googlebot" content="noindex, nofollow">
<meta name="referrer" content="no-referrer"><meta name="color-scheme" content="dark"><meta name="theme-color" content="#170c19">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/vendor/bootstrap.min.css"><link rel="stylesheet" href="/css/site.css"><link rel="stylesheet" href="/css/content.css"><link rel="stylesheet" href="/css/hallmark.css"><link rel="stylesheet" href="/css/contribution-log.css">
</head><body class="content-page contribution-log"><a class="skip" href="#main">Skip to content</a>
<nav class="content-nav" aria-label="Primary"><div class="container"><a class="content-brand" href="/">Shashank Chinchli</a><div><a href="/community/?view=aws">AWS contributions</a><a href="/blog/">Blog</a></div></div></nav>
<main id="main"><header class="content-hero"><div class="container"><h1>AWS Community Builder contributions</h1><p class="log-lede">Talks, workshops, community organizing, open-source code and writing as an AWS Community Builder (AI) and AWS User Group Indore co-lead, with banners and session hours.</p>
<p class="post-meta">Unlisted page: not linked from the site, kept out of search and the sitemap. Built {TODAY.strftime('%-d %b %Y')}.</p>
<dl class="log-stats"><div><dt>Hours delivered</dt><dd>{delivered_h:g} h</dd><span>{len(delivered)} timed sessions</span></div>
<div><dt>Hours scheduled</dt><dd>{scheduled_h:g} h</dd><span>{len(scheduled)} upcoming sessions</span></div>
<div><dt>Contributions</dt><dd>{len(rows)}</dd><span>{len(untimed)} without documented hours</span></div></dl>
<p class="log-note">Hours come from documented session start and end times only. Code, articles, videos and talks without a published time show “Not recorded” rather than an estimate. Presenter and organizer credits for the same SAA-C03 week are one row and count once.</p>
</div></header>
<div class="container"><section class="log-banners" aria-labelledby="h-banners"><h2 id="h-banners">SAA-C03 bootcamp banners</h2><div class="log-gallery">{gallery}</div></section>
{log}</div></main>
<script>document.querySelectorAll("img[data-fallback]").forEach(function(i){{i.addEventListener("error",function(){{if(i.dataset.fallback&&i.src.indexOf(i.dataset.fallback)<0)i.src=i.dataset.fallback}})}})</script>
<footer class="content-footer"><div class="container"><p>© {TODAY.year} Shashank Chinchli · Views are my own and not of my employer</p><a href="/">Architecture portfolio</a></div></footer>
</body></html>
'''
page = ROOT / ROUTE.strip('/') / 'index.html'
page.parent.mkdir(exist_ok=True)
page.write_text(link_sources(html))
print(f'Rendered {ROUTE}: {len(rows)} rows, {delivered_h:g} h delivered over {len(delivered)} sessions, '
      f'{scheduled_h:g} h scheduled over {len(scheduled)}, {len(untimed)} without hours.')
