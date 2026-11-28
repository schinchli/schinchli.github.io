"""Render the public contribution archive from dated, sourced records."""
from pathlib import Path
from datetime import datetime
from html import escape as esc
import json, re

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / 'data/aws-contributions.json').read_text())
records = data['records']
priority = ['AWS User Group Indore', 'AWS User Group Bengaluru', 'AWS User Group Pune',
            'AWS User Group Mumbai', 'AWS User Group Bhopal', 'AWS User Group Hyderabad',
            'AWS User Group Vadodara', 'AWS User Group Nashik',
            'AWS UG Women in Tech Nepal', 'CHARUSAT student community']
hosts = sorted({r['host'] for r in records}, key=lambda h: (priority.index(h) if h in priority else len(priority), h))
years = sorted({r['date'][:4] for r in records}, reverse=True)

def date_label(date):
    if len(date) == 4:
        return date + ' · exact date not recorded'
    return datetime.strptime(date, '%Y-%m' if len(date) == 7 else '%Y-%m-%d').strftime('%b %Y' if len(date) == 7 else '%d %b %Y').lstrip('0')

def entry(record):
    role = record['role']
    # Status badges are generated locally; all other role text is escaped.
    if not re.fullmatch(r'<span class="status (merged|open)">(Merged|Open)</span> · Contributor', role):
        role = esc(role)
    links = ''.join(f'<a href="{esc(url, quote=True)}">{esc(label)}</a>' for url, label in record['links'])
    fields = [("Event", record.get('event')), ("Host", record['host'] if record.get('event') else None), ("Where", record.get('location')), ("Topic", record.get('topic'))]
    collaboration = record.get('collaboration')
    if collaboration:
        fields.append((collaboration['label'], ', '.join(collaboration['names'])))
    facts = '<dl class="event-facts">' + ''.join(f'<div><dt>{esc(label)}</dt><dd>{esc(value)}</dd></div>' for label, value in fields if value) + '</dl>' if record.get('event') else ''
    photos = '<div class="event-gallery">' + ''.join(f'<figure><a href="{esc(p["src"],quote=True)}"><img src="{esc(p["src"],quote=True)}" loading="lazy" decoding="async" alt="{esc(p["alt"],quote=True)}"></a><figcaption>{esc(p["caption"])} · <a href="{esc(p["source"],quote=True)}">Source</a></figcaption></figure>' for p in record.get('photos', [])) + '</div>' if record.get('photos') else ''
    return f'''<article class="timeline-entry"><div class="timeline-date"><time datetime="{record['date']}">{date_label(record['date'])}</time><span class="timeline-category">{esc(record['category'])}</span></div><div><h4>{esc(record['title'])}</h4><p class="timeline-role">{role}</p><p>{esc(record['body'])}</p>{facts}<div class="links">{links}</div>{photos}{record.get('photo','')}</div></article>'''

archive = ''
for year in years:
    rows = [r for r in records if r['date'].startswith(year)]
    groups = ''
    for host in hosts:
        entries = sorted((r for r in rows if r['host'] == host), key=lambda r: r['date'], reverse=True)
        if not entries:
            continue
        groups += f'<section class="host-group" data-host="{esc(host,quote=True)}" aria-label="{esc(host,quote=True)} contributions in {year}"><h3>{esc(host)}</h3>{"".join(entry(r) for r in entries)}</section>'
    archive += f'<details class="year-archive" id="year-{year}" {"open" if year == years[0] else ""}><summary><span>{year}</span><span class="year-count">{len(rows)} {"contribution" if len(rows)==1 else "contributions"}</span></summary>{groups}</details>'

options = ''.join(f'<option value="{esc(host,quote=True)}">{esc(host)}</option>' for host in hosts)
stats = [(len(records), 'documented contributions'), (sum('event' in r for r in records), 'session & program records'), (sum(r['category']=='Writing' for r in records), 'published articles'), (sum('status merged' in r['role'] or 'status open' in r['role'] for r in records), 'Strands pull requests')]
impact = '<div class="impact-grid">' + ''.join(f'<div><strong>{n}</strong><span>{label}</span></div>' for n,label in stats) + '</div>'
directory = '<details class="community-directory" id="community-sources"><summary>Explore the community event archives</summary><div class="community-source-grid">' + ''.join(f'<a href="{esc(c["archive"],quote=True)}"><strong>{esc(c["name"])}</strong><span>{esc(c["note"])}</span></a>' for c in data.get('communities',[])) + '</div></details>'
section = f''' <section class="block alt" aria-labelledby="h-record"><div class="container">
<div class="impact-heading"><p class="section-label">THE WORK, DOCUMENTED</p><h2>Architecture shared.<br>Community strengthened.</h2><p>Teaching, building and sharing practical cloud architecture across AWS communities.</p></div>{impact}<p class="impact-note">Counts reflect this archive, not attendance or unique-event totals. Session records include individual bootcamp weeks and the overall program. Of the 13 Strands pull requests, 5 are merged and 8 are open as of 28 November 2026.</p>{directory}<div class="bootcamp-feature"><p class="section-label">2026 · AWS USER GROUP INDORE</p><h2>SAA-C03 community bootcamp</h2><p>Eight weeks of free AWS architecture learning with Shashank Chinchli. 14 November 2026–2 January 2027.</p><div class="links"><a href="https://www.youtube.com/playlist?list=PLMIo9wW6ySrA">Watch the complete playlist</a><a href="https://www.youtube.com/watch?v=wkTnMNkhFQc">Week 1: foundations</a><a href="https://www.youtube.com/watch?v=F8ZDbHkEUS0">Week 2: VPC networking</a><a href="https://www.youtube.com/watch?v=BxQ3jcuj8RU">Week 3: networking &amp; EC2</a><a href="https://aws-architecting-field-guide.schinchli.chatgpt.site/">Companion field guide</a></div></div>
<div class="section-heading"><h2 id="h-record">By year.<br>By community.</h2><p class="intro">Choose a community or source. Find session topics, host groups, locations, collaborators, photos and recordings. Dates run newest first within each community.</p></div>
<span id="leadership"></span><span id="code"></span>
<div class="archive-controls"><label for="host-filter">Community or source</label><select id="host-filter"><option value="">All communities &amp; sources</option>{options}</select><p id="archive-count" role="status">{len(records)} contributions · {len(hosts)} communities and sources</p></div>
{archive}<p class="byline mt-4">Record updated {data['updated']}. Dates retain the precision supported by their sources. Event websites, organizer announcements and linked recaps document the details; photographs and posters link to their original posts. Pull-request dates reflect submission or merge dates in IST; status is recorded as of this update.</p></div></section>'''
page = ROOT / 'aws-community/index.html'
s = page.read_text()
s = re.sub(r'<a href="#year-2017">2017</a>', '', s)
start = s.index('<section class="block alt" aria-labelledby="h-record">')
end = s.index('<section id="speaker"', start)
s = s[:start] + section + s[end:]
s = re.sub(r'/css/community.css\?v=[^\"]+', '/css/community.css?v=20261128d', s)
s = re.sub(r'/js/community.js\?v=[^\"]+', '/js/community.js?v=20261128d', s)
page.write_text(s)
print(f'Rendered {len(records)} contributions, {len(years)} years, {len(hosts)} community/source groups.')
