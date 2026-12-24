"""Render the public contribution archive from dated, sourced records."""
from pathlib import Path
from datetime import datetime
from html import escape as esc
import json, re, sys, subprocess
from source_links import link_sources
from public_metrics import metric_cards, annual_metrics, metrics, REVIEWED_LABEL

ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) == 1:
    for selected_scope in ('aws', 'all'):
        subprocess.run([sys.executable, __file__, selected_scope], check=True)
    raise SystemExit(0)
scope = sys.argv[1]
if scope not in ('aws', 'all'):
    raise SystemExit('Expected aws or all archive scope')
data = json.loads((ROOT / 'data/aws-contributions.json').read_text())
records = [r for r in data['records'] if scope == 'all' or 'aws' in r['ecosystems']]
if scope == 'aws':
    data['communities'] = [c for c in data['communities'] if c['name'] != 'GDG Cloud Bengaluru']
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
    title_url = record.get('titleUrl') or record['links'][0][0]
    title_html = f'<a href="{esc(title_url, quote=True)}">{esc(record["title"])}</a>'
    # Status badges are generated locally; all other role text is escaped.
    if not re.fullmatch(r'<span class="status (merged|open)">(Merged|Open)</span> · Contributor', role):
        role = esc(role)
    links = ''.join(f'<a href="{esc(url, quote=True)}">{esc(label)}</a>' for url, label in record['links'])
    fields = [("Event", record.get('event')), ("Host", record['host'] if record.get('event') else None), ("Where", record.get('location')), ("Time", record.get('time')), ("Topic", record.get('topic')), ("Recording channel", record.get('recordingChannel'))]
    collaboration = record.get('collaboration')
    if collaboration:
        fields.append((collaboration['label'], ', '.join(collaboration['names'])))
    facts = '<dl class="event-facts">' + ''.join(f'<div><dt>{esc(label)}</dt><dd>{esc(value)}</dd></div>' for label, value in fields if value) + '</dl>' if record.get('event') else ''
    learning = ''.join('<div class="session-learning"><h5>'+esc(label)+'</h5><ul>'+''.join('<li>'+esc(v)+'</li>' for v in record.get(key,[]))+'</ul></div>' for key,label in [('concepts','Concepts presented'),('demonstrations','Walkthroughs & scenarios')] if record.get(key))
    if learning: learning += '<p class="byline">'+esc(record['contentEvidence'])+'</p>'
    photos = '<div class="event-gallery">' + ''.join(f'<figure><a href="{esc(p["src"],quote=True)}"><img src="{esc(p["src"],quote=True)}" loading="lazy" decoding="async" alt="{esc(p["alt"],quote=True)}"></a><figcaption>{esc(p["caption"])} · <a href="{esc(p["source"],quote=True)}">Source</a></figcaption></figure>' for p in record.get('photos', [])) + '</div>' if record.get('photos') else ''
    mentions = '<details class="session-evidence"><summary>Mentions &amp; community feedback</summary><ul>' + ''.join(f'<li><span class="evidence-kind">{esc(m["kind"])}</span><a href="{esc(m["url"],quote=True)}">{esc(m["author"])}</a><p>{esc(m["body"])}</p></li>' for m in record.get('mentions',[])) + '</ul></details>' if record.get('mentions') else ''
    if record['tab'] in ('speaking','leadership'):
        event_photos = record.get('photos', [])
        thumbnail = record.get('thumbnail')
        if record['tab'] == 'leadership' and record['title'].startswith('AWS UG Indore Relaunch:'):
            event_photos = [data['indoreLeadership']['photo']]
        media = ''
        if thumbnail:
            first = thumbnail
            media = f'''<div class="col-md-3 event-card-media"><figure><a href="{esc(first['source'],quote=True)}" title="Open the linked event or recording in a new tab"><img src="{esc(first['src'],quote=True)}" alt="{esc(first['alt'],quote=True)}" loading="lazy" decoding="async"></a><figcaption>{esc(first['caption'])} · <a href="{esc(first['source'],quote=True)}">Source</a></figcaption></figure></div>'''
        additional_photos = '<div class="event-gallery">' + ''.join(f'<figure><a href="{esc(p["source"],quote=True)}"><img src="{esc(p["src"],quote=True)}" loading="lazy" decoding="async" alt="{esc(p["alt"],quote=True)}"></a><figcaption>{esc(p["caption"])} · <a href="{esc(p["source"],quote=True)}">Source</a></figcaption></figure>' for p in [photo for photo in event_photos if photo['src'] != thumbnail['src']]) + '</div>' if any(photo['src'] != thumbnail['src'] for photo in event_photos) else ''
        when = f'<time datetime="{record["date"]}">{date_label(record["date"])}</time>'
        if record.get('time'): when += ' · ' + esc(record['time'])
        where = esc(record.get('location') or record['host'])
        metadata = f'<p class="event-card-meta">{when} · {where}</p>'
        action = record['readerLink']
        reader_link = f'<a class="event-reader-link" href="{esc(action["url"],quote=True)}">{esc(action["label"])}</a>'
        expanded = f'<div class="event-expanded"><p class="event-role">{role}</p><p>{esc(record["body"])}</p>{facts}{learning}{additional_photos}{mentions}<div class="event-actions">{reader_link}<div class="links">{links}</div></div></div>'
        column = 'col-md-9' if media else 'col-12'
        return f'''<article class="timeline-entry event-card"><div class="row g-0">{media}<div class="{column}"><div class="entry-main"><span class="timeline-category">{esc(record['category'])}</span><h4>{title_html}</h4>{metadata}<p class="event-card-intro">{esc(record['intro'])}</p><details class="contribution-detail"><summary>Know more</summary>{expanded}</details></div></div></div></article>'''
    context = record.get('summary') or re.split(r'(?<=[.!?])\s+', record['body'])[0]
    if len(context) > 150:
        context = context[:147].rsplit(' ',1)[0].rstrip(' ,;:') + '…'
    when = f'<time datetime="{record["date"]}">{date_label(record["date"])}</time>'
    if record.get('time'): when += ' · ' + esc(record['time'])
    where = esc(record.get('location') or record['host'])
    overview = f'<p class="contribution-summary"><span><strong>When</strong> {when}</span> <span class="summary-separator" aria-hidden="true">·</span> <span><strong>Where</strong> {where}</span> <span class="summary-separator" aria-hidden="true">·</span> <span><strong>How</strong> {role} — {esc(context)}</span></p>'
    detail = f'<details class="contribution-detail"><summary>Know more</summary><div><p>{esc(record["body"])}</p>{facts}{learning}{mentions}</div></details>'
    return f'''<article class="timeline-entry"><div class="entry-main"><span class="timeline-category">{esc(record['category'])}</span><h4>{title_html}</h4>{overview}<div class="links">{links}</div>{photos}{record.get('photo','')}{detail}</div></article>'''


def render_panel(key, label, panel_id, intro):
    rows = [r for r in records if r['tab'] == key]
    panel_hosts = [h for h in hosts if any(r['host'] == h for r in rows)]
    panel_years = sorted({r['date'][:4] for r in rows}, reverse=True)
    archive = ''
    for year in panel_years:
        year_rows = [r for r in rows if r['date'].startswith(year)]
        groups = ''
        for host in panel_hosts:
            entries = sorted((r for r in year_rows if r['host'] == host), key=lambda r: r['date'], reverse=True)
            if entries:
                groups += f'<section class="host-group" data-host="{esc(host,quote=True)}" aria-label="{esc(host,quote=True)} {esc(label.lower())} in {year}"><h3>{esc(host)}</h3>{"".join(entry(r) for r in entries)}</section>'
        year_id = f'year-{year}' if key == 'speaking' else f'{key}-year-{year}'
        archive += f'<details class="year-archive" id="{year_id}" data-year="{year}" {"open" if (year == panel_years[0] or (key == "leadership" and year == data["updated"][:4])) else ""}><summary><span>{year}</span><span class="year-count">{len(year_rows)} {"record" if len(year_rows)==1 else "records"}</span></summary>{groups}</details>'
    options = ''.join(f'<option value="{esc(h,quote=True)}">{esc(h)}</option>' for h in panel_hosts)
    select_id = 'host-filter' if key == 'speaking' else f'{key}-host-filter'
    year_options = ''.join(f'<option value="{year}">{year}</option>' for year in panel_years)
    selected = key == 'speaking'
    return f'''<section class="archive-panel" id="{panel_id}" role="tabpanel" aria-labelledby="tab-{key}" tabindex="0" {"" if selected else "hidden"}>
<h2>{esc(label)}</h2><p class="intro">{intro}</p>
<div class="archive-controls"><div class="archive-search"><label for="{key}-search">Find a contribution</label><input id="{key}-search" type="search" data-archive-search placeholder="Topic, event, collaborator…" autocomplete="off"></div><div><label for="{select_id}">Community or source</label><select id="{select_id}" data-host-filter><option value="">All communities &amp; sources</option>{options}</select></div><div><label for="{key}-year">Year</label><select id="{key}-year" data-year-filter><option value="">All years</option>{year_options}</select></div><div class="archive-results"><p class="archive-count" role="status" aria-live="polite">{len(rows)} records · {len(panel_hosts)} {"host group or source" if len(panel_hosts)==1 else "host groups and sources"}</p><button type="button" data-reset-filters>Clear filters</button></div></div><p class="archive-empty" hidden>No matching contributions. Try another topic or clear the filters.</p>{archive}</section>'''

speaking = [r for r in records if r['tab'] == 'speaking']
photo_count = sum(len(r.get('photos',[])) for r in speaking)
mention_count = sum(len(r.get('mentions',[])) for r in speaking)
route = '/aws-community/' if scope == 'aws' else '/community/'
impact = metric_cards(records, route)
counts = metrics(records)
directory = '<details class="community-directory" id="community-sources"><summary>Explore the community event archives</summary><div class="community-source-grid">' + ''.join(f'<a href="{esc(c["archive"],quote=True)}"><strong>{esc(c["name"])}</strong><span>{esc(c["note"])}</span></a>' for c in data.get('communities',[])) + '</div></details>'
tabs = [('speaking','Speaking & workshops','speaking-history'),('leadership','Indore co-lead','indore-leadership'),('code','Code contributions','code'),('resources','Articles & learning','learning-resources')]
tablist = '<nav class="contribution-tabs" role="tablist" aria-label="Contribution categories">' + ''.join(f'<a href="#{pid}" role="tab" id="tab-{key}" aria-controls="{pid}" aria-selected="{str(key=="speaking").lower()}" tabindex="{0 if key=="speaking" else -1}">{esc(label)}<span>{sum(r["tab"]==key for r in records)}</span></a>' for key,label,pid in tabs) + '</nav>'
panels = render_panel('speaking','Speaking & workshops','speaking-history','Talks, technical workshops, community hosting and teaching sessions, grouped by year and host. Browse the event cards by year and community. Choose Know more for my role, session topics, collaborators and recordings.')
leadership = data['indoreLeadership']
photo = leadership['photo']
feature = f'''<div class="indore-lead-intro"><p>I co-lead AWS User Group Indore with Suyog Mittal, organizing practical AWS learning and the eight-week SAA-C03 study program.</p><div class="links"><a href="{esc(leadership['organizerSource'],quote=True)}">Meet the organizing team</a><a href="{esc(leadership['instagram'],quote=True)}">Instagram · @awsugindore</a><a href="https://www.youtube.com/playlist?list=PLMIo9wW6ySrA">Bootcamp recordings</a></div><p class="byline">As of {REVIEWED_LABEL}: 2 relaunch-day event listings and {counts['programWeeks']} bootcamp sessions, {counts['completedWeeks']} past and {counts['scheduledWeeks']} scheduled. The re:Invent 2026 re:Cap meetup is listed under Speaking &amp; workshops.</p></div>'''

lead_panel = render_panel('leadership','AWS UG Indore co-leader & co-organizer','indore-leadership','The 2026 relaunch and documented event schedule, arranged by year. Presenter credits are listed separately from my organizing role. Upcoming sessions retain their scheduled status; the bootcamp program also appears in learning resources.')
lead_panel = lead_panel.replace('<div class="archive-controls">',feature+'<div class="archive-controls">',1)
panels += lead_panel
panels += render_panel('code','AWS code contributions','code',f'Merged AWS and Strands SDK fixes, samples and documentation. All {counts["mergedPRs"]} Strands pull requests listed here are merged.')
panels += render_panel('resources','Articles, tutorials & learning initiatives','learning-resources','Published architecture articles, independent video tutorials and community learning programs. Speaking engagements and code proposals have their own tabs. <a href="/blog/">Browse the blog</a> or <a href="https://www.youtube.com/playlist?list=PLMIo9wW6ySrA">watch the Indore SAA-C03 playlist</a>.')
scope_links = '<nav class="archive-scope" aria-label="Community archive scope">' + ''.join(f'<a href="{url}" '+('aria-current="page"' if key == scope else '')+f'>{label}</a>' for key,url,label in [('aws','/aws-community/','AWS contributions'),('all','/community/','All DevRel activities')]) + '</nav>'
section = f'''<section class="block alt" aria-labelledby="h-record"><div class="container">
{scope_links}<div class="impact-heading"><p class="section-label">Engineering, teaching and community</p><h2 id="h-record">Public work.<br>Year by year.</h2><p>Architecture shared through code, technical writing, workshops and community programs.</p></div>{impact}{annual_metrics(records)}{tablist}<noscript><style>.archive-panel[hidden]{{display:block!important}}.contribution-tabs a{{display:inline-flex!important}}</style><p>JavaScript is disabled; all four archives are shown below.</p></noscript>{panels}{directory}<a id="leadership" href="#indore-leadership">Explore Indore leadership</a><p class="byline mt-4">Archive refreshed {data['updated']}. Dates and session times retain their source precision; times appear only where documented. Photographs, mentions and comments link to their original sources. Code status dates are preserved in the code tab.</p></div></section>'''
route = '/aws-community/' if scope == 'aws' else '/community/'
page = ROOT / route.strip('/') / 'index.html'
s = (ROOT / 'aws-community/index.html').read_text()
start = s.index('<section class="block alt" aria-labelledby="h-record">')
end = s.index('<section id="speaker"', start)
s = s[:start] + section + s[end:]
s = re.sub(r'/css/community.css\?v=[^\"]+', '/css/community.css?v=20261129g', s)
s = re.sub(r'/js/community.js\?v=[^\"]+', '/js/community.js?v=20261129g', s)
s = s.replace('AWS contributions.<br>Year by year.', 'Speaking &amp; workshops.<br>Year by year.')
s = s.replace('A dated record of my AWS community leadership, teaching, speaking, published architecture, and open-source work.', 'Talks, workshops and community hosting, with session topics, photos and public mentions. Explore code contributions and learning resources in their own tabs.')
s = re.sub(r'(?:Records through|Speaking archive reviewed) \d+ \w+ \d{4}', f"Speaking archive reviewed {datetime.strptime(data['updated'], '%Y-%m-%d').strftime('%-d %B %Y')}", s, count=1)
title = 'AWS Community Contributions | Shashank Chinchli' if scope == 'aws' else 'DevRel & Community Contributions | Shashank Chinchli'
description = 'AWS talks, workshops, user-group leadership, articles and code contributions by Shashank Chinchli, with dates, event thumbnails and recordings.' if scope == 'aws' else 'Explore Shashank Chinchli’s developer relations activities: technical speaking, workshops, community leadership, writing and open-source contributions.'
label = 'AWS contributions' if scope == 'aws' else 'DevRel & community'
s = re.sub(r'<title>.*?</title>', '<title>'+esc(title)+'</title>', s, count=1)
s = re.sub(r'(<meta (?:name|property)="(?:description|og:description|twitter:description)" content=")[^"]*(")', lambda m:m[1]+esc(description,quote=True)+m[2], s)
s = re.sub(r'(<meta (?:name|property)="(?:og:title|twitter:title)" content=")[^"]*(")', lambda m:m[1]+esc(title,quote=True)+m[2], s)
s = re.sub(r'(<link rel="canonical" href=")[^"]*(")',lambda m:m[1]+'https://schinchli.github.io'+route+m[2],s)
s = re.sub(r'(<meta property="og:url" content=")[^"]*(")',lambda m:m[1]+'https://schinchli.github.io'+route+m[2],s)
s = re.sub(r'<body class="community-page"[^>]*>',f'<body class="community-page" data-archive-scope="{scope}">',s,count=1)
s = re.sub(r'(<nav class="community-nav" aria-label=")[^"]*(")',lambda m:m[1]+esc(label,quote=True)+m[2],s,count=1)
s = re.sub(r'(<a class="brand" href="/">).*?(</a>)',lambda m:m[1]+'Shashank Chinchli / '+esc(label)+m[2],s,count=1)
s = re.sub(r'<h1>.*?</h1>','<h1>'+('AWS contributions.<br>Community by community.' if scope == 'aws' else 'Developer relations.<br>Community by community.')+'</h1>',s,count=1,flags=re.S)
s = s.replace('Bengaluru-based AWS speaker, technical emcee, and workshop facilitator.', 'Bengaluru-based technical speaker, emcee, and workshop facilitator.' if scope == 'all' else 'Bengaluru-based AWS speaker, technical emcee, and workshop facilitator.')
def schema_scope(match):
    schema = json.loads(match[1])
    for item in schema['@graph']:
        if item['@type'] == 'ProfilePage':
            item.update({'@id':'https://schinchli.github.io'+route+'#profile','url':'https://schinchli.github.io'+route,'name':title,'description':description})
        elif item['@type'] == 'BreadcrumbList':
            item['itemListElement'][-1].update({'name':label,'item':'https://schinchli.github.io'+route})
        elif item['@type'] == 'Service':
            item['url']='https://schinchli.github.io'+route+'#speaker'
            if scope == 'all':item['name']='Technical speaking, emceeing and developer workshops'
    return '<script type="application/ld+json">'+json.dumps(schema).replace('<','\\u003c')+'</script>'
s = re.sub(r'<script type="application/ld\+json">(.*?)</script>',schema_scope,s,count=1,flags=re.S)
page.parent.mkdir(exist_ok=True)
page.write_text(link_sources(s))
if scope == 'all':
    for filename in ('index.html','portfolio/index.html'):
        home = ROOT / filename
        text = home.read_text()
        text = re.sub(r'<div class="proof-metrics">.*?</div>', lambda _: metric_cards(records, css='proof-metrics'), text, count=1, flags=re.S)
        home.write_text(link_sources(text))
print(f'Rendered {scope}: {len(records)} records across 4 tabs; {len(speaking)} speaking records, {photo_count} photos, {mention_count} public mentions.')
