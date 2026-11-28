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
            'AWS Community Day Vadodara', 'AWS Community Day Nashik',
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
    return f'''<article class="timeline-entry"><div class="timeline-date"><time datetime="{record['date']}">{date_label(record['date'])}</time><span class="timeline-category">{esc(record['category'])}</span></div><div><h4>{esc(record['title'])}</h4><p class="timeline-role">{role}</p><p>{esc(record['body'])}</p><div class="links">{links}</div>{record.get('photo','')}</div></article>'''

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
section = f'''<section class="block alt" aria-labelledby="h-record"><div class="container">
<div class="bootcamp-feature"><p class="section-label">2026 · AWS USER GROUP INDORE</p><h2>SAA-C03 community bootcamp</h2><p>Eight weeks of free AWS architecture learning with Shashank Chinchli. 14 November 2026–2 January 2027.</p><div class="links"><a href="https://www.youtube.com/playlist?list=PLMIo9wW6ySrA">Watch the complete playlist</a><a href="https://www.youtube.com/watch?v=wkTnMNkhFQc">Week 1: foundations</a><a href="https://www.youtube.com/watch?v=F8ZDbHkEUS0">Week 2: VPC networking</a><a href="https://www.youtube.com/watch?v=BxQ3jcuj8RU">Week 3: networking &amp; EC2</a><a href="https://aws-architecting-field-guide.schinchli.chatgpt.site/">Companion field guide</a></div></div>
<div class="section-heading"><h2 id="h-record">By year.<br>By community.</h2><p class="intro">Choose a community or source. Each year groups related work together, with dates newest first within each group. Roles and supporting links accompany every record.</p></div>
<span id="leadership"></span><span id="code"></span>
<div class="archive-controls"><label for="host-filter">Community or source</label><select id="host-filter"><option value="">All communities &amp; sources</option>{options}</select><p id="archive-count" role="status">{len(records)} contributions · {len(hosts)} communities and sources</p></div>
{archive}<p class="byline mt-4">Record updated {data['updated']}. Year-only records keep their original precision. Pull-request dates reflect submission or merge dates in IST; status is recorded as of this update.</p></div></section>'''
page = ROOT / 'aws-community/index.html'
s = page.read_text()
start = s.index('<section class="block alt" aria-labelledby="h-record">')
end = s.index('<section id="speaker"', start)
s = s[:start] + section + s[end:]
s = re.sub(r'/css/community.css\?v=[^\"]+', '/css/community.css?v=20261128c', s)
s = re.sub(r'/js/community.js\?v=[^\"]+', '/js/community.js?v=20261128c', s)
page.write_text(s)
print(f'Rendered {len(records)} contributions, {len(years)} years, {len(hosts)} community/source groups.')
