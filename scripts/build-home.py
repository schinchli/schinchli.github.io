"""Build the homepage (index.html) from the site's data files.

Inputs: data/home.json, data/aws-contributions.json, content/external-posts.json
and content/posts/*.md front matter. Output: index.html, img/covers/*.svg and
the homepage entry of sitemap.xml.

Every contribution renders as an image-first card: hero image or event photo on
the left, then title, meta and a short summary. Images that cannot be fetched
fall back to a generated cover in img/covers/.

Run: python3 scripts/build-home.py   (or npm run build:home)
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://schinchli.github.io'
TODAY = date.today().isoformat()

home = json.loads((ROOT / 'data/home.json').read_text())
archive = json.loads((ROOT / 'data/aws-contributions.json').read_text())
external = json.loads((ROOT / 'content/external-posts.json').read_text())
records = archive['records']

MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()


def e(value) -> str:
    return escape(str(value), quote=True)


def nice_date(value: str) -> str:
    parts = str(value).split('-')
    if len(parts) == 3:
        return f'{int(parts[2])} {MONTHS[int(parts[1]) - 1]} {parts[0]}'
    if len(parts) == 2:
        return f'{MONTHS[int(parts[1]) - 1]} {parts[0]}'
    return parts[0]


def slug(value: str) -> str:
    return re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')[:60]


TOPIC_WORDS = {
    'ai': r'bedrock|\bai\b|agent|genai|generative|\bllm|\brag\b|nova|strands|rekognition|machine learning|antigravity|\bmcp\b|amazon q|chatbot',
    'security': r'secur|guardrail|\biam\b|vulnerab|zero trust|compliance|protect',
    'devsecops': r'gitlab|gitops|devsecops|ci/cd|kubernetes|terraform|\bduo\b|\bsdk\b|pull request|docs',
    'certification': r'certif|saa-c03|exam|practitioner|study|aif-c01|sap-c02|bootcamp|roadmap',
    'community': r'user group|community|meetup|\bug\b|relaunch|student|university|charusat|women in tech',
    'architecture': r'architect|\bvpc\b|network|\bec2\b|well-architected|storage|database|serverless|transit gateway|direct connect|scaling|hybrid|organizations',
}
TOPIC_LABELS = {
    'ai': 'Generative & agentic AI', 'security': 'Cloud security', 'architecture': 'Architecture',
    'devsecops': 'DevSecOps & open source', 'certification': 'Certification & learning', 'community': 'Community',
}


def topics(*texts: str, extra: str = '') -> str:
    blob = ' '.join(t for t in texts if t).lower()
    found = {t for t, rx in TOPIC_WORDS.items() if re.search(rx, blob)} | set(extra.split())
    return ' '.join(sorted(found)) or 'architecture'


# ---------- generated fallback covers ----------
COVER_DIR = ROOT / 'img/covers'
COVER_DIR.mkdir(parents=True, exist_ok=True)


def wrap(text: str, width: int) -> list[str]:
    words, lines, line = text.split(), [], ''
    for w in words:
        if len(line) + len(w) + 1 > width and line:
            lines.append(line)
            line = w
        else:
            line = f'{line} {w}'.strip()
    lines.append(line)
    return lines[:4]


def cover(title: str, kicker: str) -> str:
    """Write a 1200x630 SVG cover (used only when no hero image is available)."""
    name = f'{slug(title)}.svg'
    lines = wrap(title, 30)
    tspans = ''.join(f'<tspan x="80" dy="{0 if i == 0 else 70}">{e(l)}</tspan>' for i, l in enumerate(lines))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630" role="img" aria-label="{e(title)}">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1c0f22"/><stop offset=".6" stop-color="#3a1630"/><stop offset="1" stop-color="#5a2340"/></linearGradient></defs>
<rect width="1200" height="630" fill="url(#g)"/>
<circle cx="1040" cy="120" r="220" fill="#efb38d" opacity=".08"/><circle cx="1120" cy="560" r="160" fill="#efb38d" opacity=".06"/>
<text x="80" y="120" fill="#efb38d" font-family="Manrope,Arial,sans-serif" font-size="30" font-weight="700" letter-spacing="4">{e(kicker.upper())}</text>
<text x="80" y="250" fill="#faf0eb" font-family="Manrope,Arial,sans-serif" font-size="58" font-weight="700">{tspans}</text>
<text x="80" y="570" fill="#d8c7d4" font-family="Manrope,Arial,sans-serif" font-size="26">Shashank Chinchli · schinchli.github.io</text>
</svg>'''
    (COVER_DIR / name).write_text(svg)
    return f'/img/covers/{name}'


# ---------- markdown posts ----------
def front_matter(path: Path) -> dict:
    m = re.match(r'^---\r?\n([\s\S]*?)\r?\n---', path.read_text())
    meta = {}
    for line in (m.group(1) if m else '').splitlines():
        if ':' in line:
            k, v = line.split(':', 1)
            meta[k.strip()] = v.strip().strip('"\'')
    return meta


articles = []
for path in sorted((ROOT / 'content/posts').glob('*.md')):
    meta = front_matter(path)
    if meta.get('draft') == 'true':
        continue
    articles.append({**meta, 'url': f'/blog/{path.stem}/', 'publication': 'On this website'})
articles.append({
    'title': 'Enforce calendar rules in code when building an AI agent', 'date': '2026-10-31', 'category': 'Architecture',
    'publication': 'On this website', 'url': '/writing/reliable-ai-tools/',
    'description': 'Typed tools, conflict checks, trade-offs and validation with Strands Agents, Amazon Bedrock and SQLite.',
    'image': 'https://opengraph.githubassets.com/1/schinchli/strands-calendar-agent',
    'imageAlt': 'GitHub preview of the strands-calendar-agent repository that accompanies the article'})
articles += external
articles.sort(key=lambda a: a['date'], reverse=True)

# ---------- card renderer ----------
image_hosts: set[str] = set()


def card(*, title, url, image, alt, meta, body, cta, topic, badge='', fallback_kicker='Shashank Chinchli', extra_class='', second=None):
    fallback = cover(title, fallback_kicker)
    if not image:
        image, alt = fallback, f'Cover artwork for {title}'
    host = urlparse(image).hostname
    if host:
        image_hosts.add(f'https://{host}')
    search = re.sub(r'<[^>]+>', ' ', f'{title} {meta} {body} {badge}').lower()
    search = re.sub(r'\s+', ' ', search).strip()
    second_html = f'<img src="{e(second["src"])}" alt="{e(second["alt"])}" width="480" height="135" loading="lazy" decoding="async">' if second else ''
    badge_html = f'<span class="hc-badge">{e(badge)}</span>' if badge else ''
    return (f'<article class="hc{extra_class}" data-topics="{e(topic)}" data-search="{e(search)}">'
            f'<a class="hc-media{" hc-duo" if second else ""}" href="{e(url)}" tabindex="-1" aria-hidden="true">'
            f'<img src="{e(image)}" data-fallback="{e(fallback)}" alt="{e(alt)}" width="480" height="270" loading="lazy" decoding="async" referrerpolicy="no-referrer">{second_html}</a>'
            f'<div class="hc-body"><p class="hc-meta">{meta}{badge_html}</p>'
            f'<h3><a href="{e(url)}">{e(title)}</a></h3>'
            f'<p class="hc-text">{e(body)}</p>'
            f'<a class="hc-cta" href="{e(url)}">{e(cta)} <span aria-hidden="true">↗</span></a></div></article>')


# Articles
article_cards = ''.join(card(
    title=a['title'], url=a['url'], image=a.get('image'), alt=a.get('imageAlt', ''),
    meta=f'<time datetime="{e(a["date"])}">{nice_date(a["date"])}</time><span>{e(a["publication"])}</span>',
    body=a.get('description', ''), cta='Read the article', badge=a.get('category', ''),
    topic=topics(a['title'], a.get('description', ''), a.get('category', '')), fallback_kicker=a['publication'])
    for a in articles)

# Talks (speaking records, excluding bootcamp week recordings shown under Community)
talks = [r for r in records if r['tab'] == 'speaking' and 'SAA-C03' not in r['title'] and not r['readerLink']['url'].startswith('/portfolio/#also')]
talks.sort(key=lambda r: r['date'], reverse=True)

# In-person 2026 recap: past sessions with a venue, in date order
PLACES = ['Bengaluru', 'Indore', 'Mumbai', 'Bhopal', 'CHARUSAT']
recap = sorted((r for r in talks if r['date'].startswith('2026') and r['date'] <= TODAY and not r['location'].startswith('Online')), key=lambda r: r['date'])
recap_place = {r['title']: next(p for p in PLACES if p in r['location']) for r in recap}
recap_places = ''.join(f'<li><strong>{n}</strong> {p}</li>' for p in PLACES if (n := list(recap_place.values()).count(p)))
recap_cards = ''.join(
    f'<li><a class="yr-card" href="{e(r["readerLink"]["url"])}"><img src="{e(r["thumbnail"]["src"])}" alt="{e(r["thumbnail"]["alt"])}" width="480" height="270" loading="lazy" decoding="async">'
    f'<span class="yr-meta"><time datetime="{e(r["date"])}">{nice_date(r["date"])}</time> · {recap_place[r["title"]]}</span>'
    f'<strong class="yr-title">{e(r["title"])}</strong><span class="yr-event">{e(r["role"])} · {e(r["event"] if r["event"] != r["title"] else r["host"])}</span></a></li>' for r in recap)


def record_card(r, cta=None, badge=None):
    thumb = r.get('thumbnail') or {}
    where = ', '.join(x for x in [r.get('host', ''), r.get('location', '')] if x)
    upcoming = r['date'] > TODAY
    return card(
        title=r['title'], url=r['readerLink']['url'], image=thumb.get('src'), alt=thumb.get('alt', ''),
        meta=f'<time datetime="{e(r["date"])}">{nice_date(r["date"])}</time><span>{e(where)}</span>',
        body=r.get('intro') or r.get('body', ''), cta=cta or r['readerLink'].get('label', 'Explore'),
        badge=badge or ('Upcoming' if upcoming else r.get('role', '')),
        topic=topics(r['title'], r.get('topic', ''), r.get('body', ''), r.get('host', '')),
        fallback_kicker=r.get('host') or 'Session', second=r.get('cardPhoto'))


talk_cards = ''.join(record_card(r) for r in talks)

# Community leadership
leaders = sorted([r for r in records if r['tab'] == 'leadership'], key=lambda r: r['date'], reverse=True)
community_cards = ''.join(record_card(r) for r in leaders)

# Videos: long-form first, Shorts in their own tab
long_cards = short_cards = ''
for v in sorted(home['videos'], key=lambda v: v['date'], reverse=True):
    url = f'https://www.youtube.com/shorts/{v["id"]}' if v.get('short') else f'https://www.youtube.com/watch?v={v["id"]}'
    c = card(title=v['title'], url=url, image=f'https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg',
             alt=f'YouTube thumbnail: {v["title"]}',
             meta=f'<time datetime="{e(v["date"])}">{nice_date(v["date"])}</time><span>{"Event recording on YouTube" if v["kind"] == "Talk recording" else "Mr Cloud Architect on YouTube"}</span>',
             body=v['body'], cta='Watch on YouTube', badge=v['kind'],
             topic=topics(v['title'], v['body'], extra=v.get('topics', '')), fallback_kicker='YouTube')
    if v.get('short'): short_cards += c
    else: long_cards += c

def vpanel(pid, label, cards, shown):
    return (f'<div class="vpanel" id="vp-{pid}" role="tabpanel" aria-labelledby="vt-{pid}"{"" if shown else " hidden"}>'
            f'<h3 class="vpanel-h">{label}</h3><div class="hc-grid" data-limit="6">{cards}</div>'
            f'<button type="button" class="show-more" hidden>Show all</button>'
            f'<p class="empty" hidden>Nothing here matches that filter.</p></div>')
video_cards = ''
video_panels = (f'<div class="vtabs" role="tablist" aria-label="Video type">'
                f'<button type="button" role="tab" id="vt-long" aria-controls="vp-long" aria-selected="true">Long videos</button>'
                f'<button type="button" role="tab" id="vt-shorts" aria-controls="vp-shorts" aria-selected="false" tabindex="-1">Shorts</button></div>'
                + vpanel('long', 'Long videos', long_cards, True) + vpanel('shorts', 'Shorts', short_cards, False))

# Projects
project_cards = ''.join(card(title=p['title'], url=p['url'], image=p['image'], alt=p['imageAlt'],
                             meta=e(p['label']), body=p['body'], cta='Explore the project', badge='Project',
                             topic=topics(p['title'], p['body'], extra=p.get('topics', '')), fallback_kicker='Project')
                        for p in home['projects'])

# Open source
code_cards = ''
code = sorted([r for r in records if r['tab'] == 'code'], key=lambda r: (('Merged' not in r['role']), r['date']), reverse=False)
code = sorted(code, key=lambda r: r['date'], reverse=True)
code = sorted(code, key=lambda r: 'Merged' not in r['role'])
for g in home['gitlab']:
    code_cards += card(title=g['title'], url=g['url'], image=None, alt='',
                       meta=f'<time datetime="{g["date"]}">{nice_date(g["date"])}</time><span>{e(g["repo"])}</span>', body=g['body'],
                       cta='View the merge request', badge=g['status'], topic='devsecops', fallback_kicker='GitLab merge request')
for r in code:
    link = r['links'][0][0]
    m = re.match(r'https://github\.com/([^/]+)/([^/]+)/(pull|issues)/(\d+)', link)
    image = f'https://opengraph.githubassets.com/1/{m.group(1)}/{m.group(2)}/{m.group(3)}/{m.group(4)}' if m else None
    status = re.sub(r'<[^>]+>', '', r['role']).split('·')[0].strip()
    if 'Closed' in r['role']:
        status = 'Closed'
    if 'Issue' in r['role']:
        status = 'Issue'
    repo = f'{m.group(1)}/{m.group(2)}' if m else r.get('host', '')
    code_cards += card(title=r['title'], url=link, image=image, alt=f'GitHub preview of {repo} #{m.group(4) if m else ""}',
                       meta=f'<time datetime="{e(r["date"])}">{nice_date(r["date"])}</time><span>{e(repo)}</span>',
                       body=r.get('intro') or re.sub(r'<[^>]+>', '', r.get('body', '')), cta='View on GitHub', badge=status,
                       topic=topics(r['title'], r.get('body', ''), extra='devsecops'), fallback_kicker='Open source')

# ---------- counts ----------
counts = {
    'articles': len(articles), 'talks': len(talks), 'videos': len(home['videos']),
    'code': len(home['gitlab']) + len(code), 'community': len(leaders), 'projects': len(home['projects']),
    'merged': sum('Merged' in r['role'] for r in code) + sum(g['status'] == 'Merged' for g in home['gitlab']),
}

# ---------- icons ----------
ICONS = {
    'linkedin': '<path d="M4 9h3v11H4zM5.5 4a1.75 1.75 0 1 1 0 3.5 1.75 1.75 0 0 1 0-3.5zM10 9h2.9v1.5h.04c.4-.76 1.38-1.56 2.84-1.56 3.04 0 3.6 2 3.6 4.6V20h-3v-5.6c0-1.34-.03-3.06-1.86-3.06-1.87 0-2.15 1.46-2.15 2.96V20H10z"/>',
    'youtube': '<path d="M21.6 7.2a2.5 2.5 0 0 0-1.77-1.77C18.25 5 12 5 12 5s-6.25 0-7.83.43A2.5 2.5 0 0 0 2.4 7.2 26 26 0 0 0 2 12a26 26 0 0 0 .4 4.8 2.5 2.5 0 0 0 1.77 1.77C5.75 19 12 19 12 19s6.25 0 7.83-.43a2.5 2.5 0 0 0 1.77-1.77A26 26 0 0 0 22 12a26 26 0 0 0-.4-4.8zM10 15V9l5.2 3z"/>',
    'instagram': '<path d="M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10zm0 8.2a3.2 3.2 0 1 1 0-6.4 3.2 3.2 0 0 1 0 6.4zM17.3 5.5a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z"/><path d="M16.5 2h-9A5.5 5.5 0 0 0 2 7.5v9A5.5 5.5 0 0 0 7.5 22h9a5.5 5.5 0 0 0 5.5-5.5v-9A5.5 5.5 0 0 0 16.5 2zm3.7 14.5a3.7 3.7 0 0 1-3.7 3.7h-9a3.7 3.7 0 0 1-3.7-3.7v-9a3.7 3.7 0 0 1 3.7-3.7h9a3.7 3.7 0 0 1 3.7 3.7z"/>',
    'github': '<path d="M12 2a10 10 0 0 0-3.16 19.49c.5.09.68-.22.68-.48v-1.7c-2.78.6-3.37-1.34-3.37-1.34-.45-1.16-1.11-1.47-1.11-1.47-.9-.62.07-.6.07-.6 1 .07 1.53 1.03 1.53 1.03.9 1.52 2.34 1.08 2.91.83.09-.65.35-1.09.63-1.34-2.22-.25-4.55-1.11-4.55-4.94 0-1.09.39-1.98 1.03-2.68-.1-.25-.45-1.27.1-2.65 0 0 .84-.27 2.75 1.02a9.6 9.6 0 0 1 5 0c1.91-1.29 2.75-1.02 2.75-1.02.55 1.38.2 2.4.1 2.65.64.7 1.03 1.59 1.03 2.68 0 3.84-2.34 4.68-4.57 4.93.36.31.68.92.68 1.85v2.75c0 .27.18.58.69.48A10 10 0 0 0 12 2z"/>',
    'gitlab': '<path d="M12 21 3.2 14.6a.9.9 0 0 1-.33-1L4 9.9 6.2 3.3a.4.4 0 0 1 .76 0L9.2 9.9h5.6l2.24-6.6a.4.4 0 0 1 .76 0L20 9.9l1.13 3.7a.9.9 0 0 1-.33 1z"/>',
    'aws': '<path d="M7 15.5c3 1.9 7 2.3 10.6.6.4-.2.8.2.4.5-3.5 2.3-8.4 2.2-11.4-.6-.3-.3 0-.7.4-.5zM18.1 14.8c.9-.1 2 .1 2.2.4.2.3-.1 1.8-1 2.6-.2.2-.4.1-.3-.1.3-.7.8-1.9.6-2.2-.2-.3-1.3-.2-1.8-.1-.2 0-.2-.2.3-.6zM5 6h2.2l2 6 2-6h2l2 6 2-6H19l-3 9h-2l-2-6-2 6H8z"/>',
    'badge': '<path d="M12 2 4 5v6c0 5 3.4 9.7 8 11 4.6-1.3 8-6 8-11V5zm-1.2 14.2-3.5-3.5 1.4-1.4 2.1 2.1 4.9-4.9 1.4 1.4z"/>',
    'mentor': '<path d="M12 3 1 9l11 6 9-4.9V17h2V9zM5 13.2v4L12 21l7-3.8v-4L12 17z"/>',
}


def icon(name: str) -> str:
    return f'<svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true" focusable="false">{ICONS[name]}</svg>'


social_links = ''.join(f'<a class="soc" href="{e(s["url"])}" rel="me" aria-label="{e(s["name"])} ({e(s["handle"])})" title="{e(s["name"])}">{icon(s["icon"])}<span>{e(s["name"])}</span></a>' for s in home['social'])

# ---------- sections ----------
NAV = [('built', 'Built'), ('expertise', 'Practice'), ('experience', 'Experience'), ('talks', 'Talks'),
       ('articles', 'Writing'), ('open-source', 'Open source'), ('community', 'Community'),
       ('credentials', 'Credentials'), ('videos', 'Videos'), ('contact', 'Contact')]
follow_links = ''.join(f'<a href="{e(s["url"])}" rel="me" aria-label="{e(s["name"])} ({e(s["handle"])})">{e(s["name"])}</a>' for s in home['social'])
nav_links = ''.join(f'<a href="#{i}">{l}</a>' for i, l in NAV)

jump = [
    ('articles', counts['articles'], 'Articles & blog posts', 'AWS Machine Learning Blog, Builder Center and more'),
    ('talks', counts['talks'], 'Talks & workshops', 'AWS Summits, Community Days, user groups, webcasts'),
    ('videos', counts['videos'], 'Videos & tutorials', 'Tutorials on Mr Cloud Architect and event recordings'),
    ('open-source', counts['code'] + counts['projects'], 'Open source & projects', f'{counts["merged"]} merged contributions to Strands Agents and GitLab'),
    ('community', counts['community'], 'Community leadership', 'AWS User Group Indore and the free SAA-C03 bootcamp'),
    ('experience', len(home['experience']), 'Experience', 'GitLab, Amazon Web Services and KPMG India'),
]
jump_html = ''.join(f'<a class="jump" href="#{i}"><strong>{n}</strong><span class="jump-t">{e(t)}</span><span class="jump-s">{e(s)}</span></a>' for i, n, t, s in jump)
chips = '<button type="button" class="chip is-on" data-topic="">All</button>' + ''.join(
    f'<button type="button" class="chip" data-topic="{k}">{e(v)}</button>' for k, v in TOPIC_LABELS.items())

highlights = ''.join(f'<li>{e(h)}</li>' for h in home['highlights'] if not h.startswith('AWS Golden Jacket'))
proof = [('14+', 'years in cloud architecture, security and enablement'),
         (str(counts['talks']), 'talks and workshops at AWS Summits, Community Days and user groups'),
         (str(counts['merged']), 'contributions merged into Strands Agents and GitLab'),
         (str(counts['articles']), 'articles, including the AWS Machine Learning Blog')]
proof_html = ''.join(f'<div><dt>{e(n)}</dt><dd>{e(t)}</dd></div>' for n, t in proof)
expertise = ''.join(f'<article class="xp"><h3>{e(x["title"])}</h3><p>{e(x["body"])}</p><p class="xp-tags">{e(x["tags"])}</p></article>' for x in home['expertise'])
timeline = ''.join(f'<li><p class="tl-when">{e(x["period"])}</p><h3>{e(x["role"])}, <span>{e(x["org"])}</span></h3><p>{e(x["body"])}</p></li>' for x in home['experience'])
creds = ''.join(f'<article class="cred"><h3>{e(c["title"])}</h3><p>{e(c["body"])}</p></article>' for c in home['credentials'])
playlists = ''.join(f'<a class="pill" href="{e(p["url"])}">{e(p["title"])}</a>' for p in home['playlists'])
insta = next(s for s in home['social'] if s['icon'] == 'instagram')
yt = next(s for s in home['social'] if s['icon'] == 'youtube')


def section(sid, eyebrow, title, intro, cards, more=None, limit=6, alt=False, extra='', panels=''):
    more_html = f'<p class="sec-more"><a href="{e(more[0])}">{e(more[1])} <span aria-hidden="true">↗</span></a></p>' if more else ''
    return (f'<section id="{sid}" class="sec{" alt" if alt else ""}" aria-labelledby="h-{sid}"><div class="wrap">'
            f'<p class="kicker">{e(eyebrow.title() if eyebrow.isupper() else eyebrow)}</p><h2 id="h-{sid}">{title}</h2><p class="sec-intro">{intro}</p>{extra}'
            + (panels or (f'<div class="hc-grid" data-limit="{limit}">{cards}</div>'
            f'<button type="button" class="show-more" hidden>Show all</button>'
            f'<p class="empty" hidden>Nothing here matches that filter.</p>')) + f'{more_html}</div></section>')


SECTIONS = {
    'articles': section('articles', 'Writing', 'Articles and blog posts',
            'Architecture walkthroughs, security guides and certification advice, newest first, including a co-authored update on the AWS Machine Learning Blog.',
            article_cards, more=('/blog/', 'Browse the full blog'), limit=6, alt=True),
    'talks': section('talks', 'Speaking', 'Talks, workshops and webcasts',
            'AWS Summits, Community Days, user groups and GitLab webcasts across India and Nepal. Each card links to the event page, recording or organiser post.',
            talk_cards, more=('/community/#speaker', 'Full speaking archive with sources'), limit=6),
    'videos': section('videos', 'Teaching', 'Videos and tutorials',
            f'Free AWS tutorials on <a href="{e(yt["url"])}">Mr Cloud Architect ({e(yt["handle"])})</a>, event recordings published by the organisers, and reels and carousels on <a href="{e(insta["url"])}">Instagram ({e(insta["handle"])})</a>.',
            video_cards, limit=6, panels=video_panels, alt=True, extra=f'<div class="pills" aria-label="YouTube playlists"><span>Playlists:</span>{playlists}</div>'),
    'open-source': section('open-source', 'Open source', 'Open source and reference projects',
            f'Reference implementations with their architecture decisions, plus {counts["merged"]} merged contributions to Strands Agents and GitLab.',
            project_cards + code_cards, more=('https://github.com/pulls?q=is%3Apr+is%3Apublic+is%3Amerged+author%3Aschinchli', 'All merged pull requests on GitHub'), limit=6),
    'community': section('community', 'Community leadership', 'AWS User Group Indore and the SAA-C03 bootcamp',
            'I co-lead AWS User Group Indore. We relaunched the group in May 2026 and run a free eight-week Solutions Architect Associate bootcamp on Saturdays, 14 November 2026 to 2 January 2027.',
            community_cards, more=('https://www.awsugindore.in/', 'Visit AWS User Group Indore'), limit=6, alt=True),
}

# ---------- Builder: what has been shipped (every tile links to its source) ----------
repo_counts: dict[str, int] = {}
for r in code:
    m = re.match(r'https://github\.com/([^/]+/[^/]+)/', r['links'][0][0])
    if m and 'Merged' in r['role']:
        repo_counts[m.group(1)] = repo_counts.get(m.group(1), 0) + 1
for g in home['gitlab']:
    if g['status'] == 'Merged':
        repo_counts[g['repo']] = repo_counts.get(g['repo'], 0) + 1
repo_rows = ''.join(f'<li><span>{e(k)}</span><b>{v}</b></li>' for k, v in sorted(repo_counts.items(), key=lambda kv: -kv[1]))
proj = {p['title']: p for p in home['projects']}


def tile(kind, title, body, tags, url, cta, cls=''):
    return (f'<article class="tile{cls}"><p class="tile-k">{e(kind)}</p><h3><a href="{e(url)}">{e(title)}</a></h3>'
            f'<p>{e(body)}</p><p class="tile-tags">{e(tags)}</p>'
            f'<a class="tile-cta" href="{e(url)}">{e(cta)} <span aria-hidden="true">↗</span></a></article>')


sow, cal, k8s, ug = proj['AWS SOW Validator'], proj['Strands Calendar Agent'], proj['learnk8s: animated Kubernetes labs'], proj['AWS User Group Indore website']
built_html = (
    '<section id="built" class="sec built" aria-labelledby="h-built"><div class="wrap">'
    '<p class="kicker">Builder</p><h2 id="h-built">What I have built and shipped</h2>'
    '<p class="sec-intro">I prove architecture in working code. Everything here is public and links to its source.</p>'
    '<div class="bento">'
    f'<article class="tile tile-merged"><p class="tile-k">Merged upstream</p><p class="tile-num">{counts["merged"]}</p>'
    '<h3>Contributions merged into Strands Agents and GitLab</h3>'
    '<p>Fixes, documentation and samples accepted by the maintainers of the Strands Agents SDK and of GitLab itself.</p>'
    f'<ul class="tile-list" aria-label="Merged contributions by repository">{repo_rows}</ul>'
    '<p class="tile-links"><a class="tile-cta" href="https://github.com/pulls?q=is%3Apr+is%3Apublic+is%3Amerged+author%3Aschinchli">Merged pull requests <span aria-hidden="true">↗</span></a>'
    '<a class="tile-cta" href="https://gitlab.com/gitlab-org/gitlab/-/merge_requests?scope=all&amp;state=merged&amp;author_username=hey.shashank">GitLab merge requests <span aria-hidden="true">↗</span></a></p></article>'
    + tile('Reference implementation', sow['title'], sow['body'], sow['label'], sow['url'], 'Read the design')
    + tile('Reference implementation', cal['title'], cal['body'], cal['label'], cal['url'], 'Read the design')
    + tile('Community platform', 'AWS User Group Indore and its SAA-C03 bootcamp',
           'I built and maintain the group’s website, and co-run a free eight-week Solutions Architect Associate bootcamp with sessions recorded to a public playlist.',
           'Web · YouTube · Meetup', ug['url'], 'Visit the site')
    + tile('Learning lab', 'learnk8s: animated Kubernetes labs', k8s['body'], k8s['label'], k8s['url'], 'Open the labs')
    + tile('Teaching channel', 'Mr Cloud Architect on YouTube',
           'Free AWS tutorials I script, record and publish, from VPC routing and security groups to Amazon Bedrock and certification study guides.',
           'YouTube · Instagram', yt['url'], 'Watch the channel')
    + tile('Publication', 'AWS Machine Learning Blog, co-author',
           'Co-authored the March 2025 update of “Build Your Own Face Recognition Service Using Amazon Rekognition”.',
           'Amazon Rekognition · AWS ML Blog',
           'https://aws.amazon.com/blogs/machine-learning/build-your-own-face-recognition-service-using-amazon-rekognition/', 'Read the post')
    + '</div></div></section>')

# ---------- AWS certification badges (Credly, decorative hero layer) ----------
AWS_CERTS = [
    ('AWS Certified Solutions Architect – Professional', '2d84e428-9078-49b6-a804-13c15383d0de'),
    ('AWS Certified Generative AI Developer – Professional', 'images/52c6e5ac-9516-4944-a4df-e31b23c9bbf2/blob'),  # Credly has no resized version
    ('AWS Certified DevOps Engineer – Professional', 'bd31ef42-d460-493e-8503-39592aaf0458'),
    ('AWS Certified Advanced Networking – Specialty', '4d08274f-64c1-495e-986b-3143f51b1371'),
    ('AWS Certified Security – Specialty', '53acdae5-d69f-4dda-b650-d02ed7a50dd7'),
    ('AWS Certified Machine Learning – Specialty', '778bde6c-ad1c-4312-ac33-2fa40d50a147'),
    ('AWS Certified Database – Specialty', '885d38e4-55c0-4c35-b4ed-694e2b26be6c'),
    ('AWS Certified Solutions Architect – Associate', '0e284c3f-5164-4b21-8660-0d84737941bc'),
    ('AWS Certified Developer – Associate', 'b9feab85-1a43-4f6c-99a5-631b88d5461b'),
    ('AWS Certified Data Engineer – Associate', 'e5c85d7f-4e50-431e-b5af-fa9d9b0596e7'),
    ('AWS Certified SysOps Administrator – Associate', 'f0d3fbb9-bfa7-4017-9989-7bde8eaf42b1'),
    ('AWS Certified Machine Learning Engineer – Associate', '1a634b4e-3d6b-4a74-b118-c0dcb429e8d2'),
    ('AWS Certified AI Practitioner', '4d4693bb-530e-4bca-9327-de07f3aa2348'),
    ('AWS Certified Cloud Practitioner', '00634f82-b07f-4bbd-a6bb-53de397fc3a6'),
]
image_hosts.add('https://images.credly.com')
cert_wall = '<div class="cert-wall" aria-hidden="true">' + ''.join(
    f'<img src="https://images.credly.com/{u if "/" in u else f"size/340x340/images/{u}/image.png"}" width="96" height="96" alt="" '
    f'loading="lazy" decoding="async" fetchpriority="low">' for _, u in AWS_CERTS) + '</div>'

# ---------- structured data ----------
homepage_old = (ROOT / 'index.html').read_text()
graph = json.loads(re.search(r'<script type="application/ld\+json">([\s\S]*?)</script>', homepage_old).group(1))['@graph']
person = next(x for x in graph if x['@type'] == 'Person')
same = [s['url'] for s in home['social']] + ['https://contributors.gitlab.com/users/hey.shashank']
person['sameAs'] = list(dict.fromkeys(same))
person['award'] = ['AWS Golden Jacket', 'AWS Community Builder (AI)']
person['jobTitle'] = 'Senior Solutions Architect'
person['award'] = [f'AWS Golden Jacket (all AWS certifications, {len(AWS_CERTS)}x AWS Certified)', 'AWS Community Builder (AI)']
person['hasCredential'] = [{'@type': 'EducationalOccupationalCredential', 'name': n, 'credentialCategory': 'certification',
                            'recognizedBy': {'@type': 'Organization', 'name': 'Amazon Web Services'}} for n, _ in AWS_CERTS]
person['alternateName'] = 'Shashank Chinchli, Senior Solutions Architect'
person['description'] = ('Senior Solutions Architect in Bengaluru, India, with 14+ years in AWS cloud architecture, '
                         'generative and agentic AI, cloud security and DevSecOps. Currently at GitLab; formerly '
                         f'Solutions Architect II and Technical Trainer at Amazon Web Services, and KPMG India. AWS Golden Jacket holder, {len(AWS_CERTS)}x AWS Certified.')
person['hasOccupation'] = [
    {'@type': 'Occupation', 'name': 'Senior Solutions Architect',
     'alternateName': ['Solutions Architect', 'Cloud Solutions Architect', 'AWS Solutions Architect'],
     'occupationLocation': {'@type': 'City', 'name': 'Bengaluru, India'},
     'skills': ['AWS solutions architecture', 'AWS Well-Architected reviews', 'Cloud migration', 'Amazon Bedrock',
                'Generative AI architecture', 'Cloud security', 'DevSecOps', 'Kubernetes', 'Serverless',
                'Infrastructure as Code', 'Technical pre-sales', 'Customer workshops']},
    {'@type': 'Occupation', 'name': 'Technical Trainer'},
    {'@type': 'Occupation', 'name': 'Technical Speaker'},
    {'@type': 'Occupation', 'name': 'Career Mentor'},
]
person['worksFor'] = {'@type': 'Organization', 'name': 'GitLab', 'url': 'https://about.gitlab.com/'}
person['alumniOf'] = [
    {'@type': 'Organization', 'name': 'Amazon Web Services', 'url': 'https://aws.amazon.com/'},
    {'@type': 'Organization', 'name': 'KPMG India'},
    {'@type': 'CollegeOrUniversity', 'name': 'Gujarat University'},
]
_lead = ['Senior Solutions Architect', 'AWS solutions architecture', 'Amazon Web Services (AWS)', 'AWS cloud migration',
         'Serverless architecture', 'AWS security', 'Generative AI on AWS']
person['knowsAbout'] = list(dict.fromkeys(_lead + person.get('knowsAbout', [])))
services = [x for x in graph if x['@type'] == 'Service']


def abs_url(u: str) -> str:
    return u if u.startswith('http') else ORIGIN + u


def abs_img(a):
    return abs_url(a['image']) if a.get('image') else ORIGIN + cover(a['title'], a.get('publication', ''))


article_items = [{'@type': 'ListItem', 'position': i + 1, 'item': {
    '@type': 'Article', 'headline': a['title'], 'url': abs_url(a['url']), 'datePublished': a['date'],
    'image': abs_img(a), 'description': a.get('description', ''), 'author': {'@id': f'{ORIGIN}/#person'},
    'publisher': {'@type': 'Organization', 'name': a['publication'] if a['publication'] != 'On this website' else 'Shashank Chinchli'}}}
    for i, a in enumerate(articles)]
video_items = [{'@type': 'ListItem', 'position': i + 1, 'item': {
    '@type': 'VideoObject', 'name': v['title'], 'description': v['body'], 'uploadDate': v['date'],
    'thumbnailUrl': f'https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg',
    'contentUrl': f'https://www.youtube.com/watch?v={v["id"]}', 'embedUrl': f'https://www.youtube.com/embed/{v["id"]}'}}
    for i, v in enumerate(home['videos'])]
ld = {'@context': 'https://schema.org', '@graph': [
    {'@type': 'WebSite', '@id': f'{ORIGIN}/#website', 'url': f'{ORIGIN}/', 'name': 'Shashank Chinchli', 'inLanguage': 'en', 'publisher': {'@id': f'{ORIGIN}/#person'}},
    {'@type': 'ProfilePage', '@id': f'{ORIGIN}/#profile', 'url': f'{ORIGIN}/', 'dateModified': home['updated'], 'isPartOf': {'@id': f'{ORIGIN}/#website'},
     'mainEntity': {'@id': f'{ORIGIN}/#person'}, 'name': 'Shashank Chinchli | Senior Solutions Architect, AWS Cloud & AI',
     'description': 'Portfolio of Shashank Chinchli, Senior Solutions Architect for AWS cloud, generative AI and DevSecOps: experience, articles, talks, videos, open-source and community contributions.',
     'primaryImageOfPage': f'{ORIGIN}/img/og.jpg'},
    person, *services,
    {'@type': 'ItemList', '@id': f'{ORIGIN}/#articles', 'name': 'Articles by Shashank Chinchli', 'itemListElement': article_items},
    {'@type': 'ItemList', '@id': f'{ORIGIN}/#videos', 'name': 'Videos by Shashank Chinchli', 'itemListElement': video_items},
]}
ld_json = json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')

# ---------- CSP ----------
INLINE_JS = "document.documentElement.classList.add('js')"
NOSCRIPT_CSS = '.hc-grid .hc{display:grid!important}.show-more{display:none!important}'


def sha(s: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() + "'"


img_src = ' '.join(["'self'", 'data:', *sorted(image_hosts)])
csp = (f"default-src 'self'; script-src 'self' {sha(INLINE_JS)}; style-src 'self' {sha(NOSCRIPT_CSS)}; font-src 'self'; "
       f"img-src {img_src}; connect-src 'none'; object-src 'none'; base-uri 'self'; form-action 'none'")

def asset_version(path: str) -> str:
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:8]


TITLE = 'Shashank Chinchli | Senior Solutions Architect, AWS Cloud & AI'
DESC = ('Shashank Chinchli, Senior Solutions Architect in Bengaluru: 14+ years in AWS cloud architecture, '
        'generative AI and DevSecOps. Ex-AWS, AWS Golden Jacket holder.')
assert len(DESC) <= 160, len(DESC)
preconnect = ''.join(f'<link rel="preconnect" href="{h}" crossorigin>' for h in sorted(image_hosts))
me_links = ''.join(f'<link rel="me" href="{e(s["url"])}">' for s in home['social'])

html = f'''<!doctype html>
<html lang="en-IN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(TITLE)}</title>
<meta name="description" content="{e(DESC)}">
<meta http-equiv="Content-Security-Policy" content="{e(csp)}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="author" content="Shashank Chinchli">
<meta name="keywords" content="Shashank Chinchli, Senior Solutions Architect, AWS Solutions Architect, Senior Solutions Architect AWS, Cloud Solutions Architect, Solutions Architect Bengaluru, Solutions Architect India, Amazon Web Services, Amazon Bedrock, generative AI, cloud security, DevSecOps, AWS Golden Jacket, AWS Community Builder, GitLab, ex-AWS">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#170c19">
<link rel="canonical" href="{ORIGIN}/">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="Shashank Chinchli’s blog" href="/blog/feed.xml">
{me_links}
{preconnect}
<link rel="preload" as="font" type="font/woff2" href="/fonts/manrope-latin.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="/fonts/fraunces-latin.woff2" crossorigin>
<link rel="preload" as="image" href="/img/shashank-chinchli.jpg" fetchpriority="high">
<meta property="og:type" content="profile">
<meta property="og:site_name" content="Shashank Chinchli">
<meta property="og:locale" content="en_IN">
<meta property="og:title" content="{e(TITLE)}">
<meta property="og:description" content="{e(DESC)}">
<meta property="og:url" content="{ORIGIN}/">
<meta property="og:image" content="{ORIGIN}/img/og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Shashank Chinchli, Senior Solutions Architect at GitLab, ex-AWS">
<meta property="profile:first_name" content="Shashank">
<meta property="profile:last_name" content="Chinchli">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(TITLE)}">
<meta name="twitter:description" content="{e(DESC)}">
<meta name="twitter:image" content="{ORIGIN}/img/og.jpg">
<meta name="twitter:image:alt" content="Shashank Chinchli, Senior Solutions Architect at GitLab, ex-AWS">
<script type="application/ld+json">{ld_json}</script>
<link rel="stylesheet" href="/css/home.css?v={asset_version('css/home.css')}">
<link rel="stylesheet" href="/css/hallmark.css?v={asset_version('css/hallmark.css')}">
<link rel="stylesheet" href="/css/signature.css?v={asset_version('css/signature.css')}">
<script>{INLINE_JS}</script>
<noscript><style>{NOSCRIPT_CSS}</style></noscript>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="topbar"><div class="wrap topbar-in"><a class="brand" href="/"><span class="mark" aria-hidden="true">SC</span>Shashank Chinchli</a>
<nav class="topnav" aria-label="Primary">{nav_links}<a href="/blog/">Blog</a><a class="topnav-follow" href="#follow">Follow</a></nav></div></header>
<main id="main">
<section id="about" class="hero" aria-labelledby="h-name">{cert_wall}<div class="wrap hero-in">
<div class="hero-copy">
<h1 id="h-name">Shashank Chinchli</h1>
<p class="hero-title">Senior Solutions Architect <span aria-hidden="true">·</span> GitLab <span aria-hidden="true">·</span> Bengaluru, India</p>
<p class="hero-statement">I design and build cloud, security and <em>generative AI</em> architectures on AWS.</p>
<p class="gj"><span class="gj-badge">AWS Golden Jacket holder</span><a class="gj-certs" href="#credentials">{len(AWS_CERTS)}x AWS Certified</a></p>
<p class="lede">I help enterprise teams turn AWS cloud, security and generative AI requirements into architecture decisions, working demos and delivery plans. 14+ years across cloud architecture, DevSecOps and agentic AI, previously at AWS and KPMG India.</p>
<ul class="highlights" aria-label="Highlights">{highlights}</ul>
<div class="cta-row"><a class="btn" href="https://www.linkedin.com/in/shashankk/">Connect on LinkedIn</a><a class="btn ghost" href="#built">See what I have built</a><a class="btn ghost" href="{e(yt["url"])}">Watch on YouTube</a></div>
</div>
<figure class="portrait"><img src="/img/shashank-chinchli.jpg" width="512" height="512" fetchpriority="high" alt="Shashank Chinchli, Senior Solutions Architect at GitLab, based in Bengaluru"><figcaption>Ex-AWS Solutions Architect II <span aria-hidden="true">·</span> AWS Community Builder (AI)</figcaption></figure>
</div>
<div class="wrap"><dl class="proof" aria-label="At a glance">{proof_html}</dl></div>
</section>

{built_html}

<section id="expertise" class="sec alt" aria-labelledby="h-expertise"><div class="wrap"><p class="kicker">Practice</p><h2 id="h-expertise">Architecture practice: AWS cloud, security and AI</h2><p class="sec-intro">I translate customer requirements into architecture options, make security and delivery trade-offs explicit, and prove designs through demos and workshops with teams across India and ASEAN.</p><div class="xp-grid">{expertise}</div></div></section>

<section id="experience" class="sec" aria-labelledby="h-experience"><div class="wrap"><p class="kicker">Experience</p><h2 id="h-experience">Where I have worked</h2><ol class="timeline">{timeline}</ol><p class="edu">{e(home["education"])}</p><p class="sec-more"><a href="/portfolio/#experience">Detailed experience and case studies <span aria-hidden="true">↗</span></a></p></div></section>

<section class="finder" aria-labelledby="h-finder"><div class="wrap">
<p class="kicker">The full record</p><h2 id="h-finder" class="finder-h">Talks, writing, code and community</h2>
<div class="jumps">{jump_html}</div>
<div class="filters" role="search"><label class="sr-only" for="q">Search all contributions</label><input id="q" type="search" placeholder="Search talks, articles, videos and code (e.g. Bedrock, security, Indore)" autocomplete="off">
<div class="chips" role="group" aria-label="Filter by topic">{chips}</div><p id="filter-status" class="filter-status" role="status" aria-live="polite"></p></div>
</div></section>

<section id="talks-2026" class="sec alt" aria-labelledby="h-talks-2026"><div class="wrap"><p class="kicker">2026 recap</p><h2 id="h-talks-2026">2026 in person: {len(recap)} talks and workshops</h2><p class="sec-intro">Every session I presented, co-led or co-hosted on site this year, from April to December. Online sessions are not counted here.</p><ul class="yr-places" aria-label="Sessions by location">{recap_places}</ul><ol class="yr-grid">{recap_cards}</ol></div></section>

{SECTIONS["talks"]}
{SECTIONS["articles"]}
{SECTIONS["open-source"]}
{SECTIONS["community"]}

<section id="credentials" class="sec" aria-labelledby="h-credentials"><div class="wrap"><p class="kicker">Credentials</p><h2 id="h-credentials">Certifications and recognition</h2><p class="sec-intro">AWS Golden Jacket holder, with Google Cloud and security credentials. Each badge shows its issue date and current validity on <a href="https://www.credly.com/users/shashank-chinchli">Credly</a>.</p><div class="cred-grid">{creds}</div></div></section>

{SECTIONS["videos"]}

<section id="contact" class="sec contact" aria-labelledby="h-contact"><div class="wrap"><p class="kicker">Contact</p><h2 id="h-contact">Discuss an architecture, a workshop or a talk</h2><p class="sec-intro">Message me on LinkedIn for professional enquiries, or book a mentoring session for career and design guidance.</p><div class="cta-row"><a class="btn" href="https://www.linkedin.com/in/shashankk/">Message on LinkedIn</a><a class="btn ghost" href="https://topmate.io/heyshashank/">Book mentoring</a><a class="btn ghost" href="/about/">About me</a></div></div></section>
</main>
<footer class="foot"><div class="wrap"><p id="follow" class="foot-follow"><span>Follow on socials</span>{follow_links}</p></div><div class="wrap foot-in"><span>© {TODAY[:4]} Shashank Chinchli. Views are my own and not of my employer. Updated {nice_date(home["updated"])}</span><span class="foot-links"><a href="/blog/">Blog</a><a href="/portfolio/">Full portfolio</a><a href="/community/">Community archive</a><a href="/community/?view=aws">AWS contributions</a><a href="{e(yt["url"])}">YouTube</a><a href="{e(insta["url"])}">Instagram</a><a href="/blog/feed.xml">RSS</a></span></div></footer>
<script src="/js/home.js?v={asset_version('js/home.js')}" defer></script>
</body>
</html>
'''
(ROOT / 'index.html').write_text(html)

# ---------- sitemap: homepage entry with images ----------
sitemap_path = ROOT / 'sitemap.xml'
sitemap = sitemap_path.read_text()
images = ['/img/shashank-chinchli.jpg', '/img/og.jpg'] + [r['thumbnail']['src'] for r in talks + leaders if r.get('thumbnail', {}).get('src', '').startswith('/img/') and not r['thumbnail']['src'].endswith('.svg')]
img_xml = ''.join(f'\n    <image:image><image:loc>{ORIGIN}{src}</image:loc></image:image>' for src in dict.fromkeys(images))
entry = f'  <url><loc>{ORIGIN}/</loc><lastmod>{home["updated"]}</lastmod><changefreq>weekly</changefreq><priority>1.0</priority>{img_xml}</url>'
sitemap = re.sub(r'  <url><loc>https://schinchli\.github\.io/</loc>[\s\S]*?</url>', lambda _: entry, sitemap, count=1)
sitemap_path.write_text(sitemap)
print(f"Built index.html: {counts}; image hosts: {sorted(image_hosts)}")
