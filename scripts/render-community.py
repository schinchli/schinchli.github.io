"""Render the public contribution archive from dated, sourced records."""
from pathlib import Path
from datetime import datetime
from html import escape as esc
import json, re
from source_links import link_sources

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
    context = record.get('summary') or re.split(r'(?<=[.!?])\s+', record['body'])[0]
    if len(context) > 150:
        context = context[:147].rsplit(' ',1)[0].rstrip(' ,;:') + '…'
    when = f'<time datetime="{record["date"]}">{date_label(record["date"])}</time>'
    if record.get('time'): when += ' · ' + esc(record['time'])
    where = esc(record.get('location') or record['host'])
    overview = f'<p class="contribution-summary"><span><strong>When</strong> {when}</span> <span class="summary-separator" aria-hidden="true">·</span> <span><strong>Where</strong> {where}</span> <span class="summary-separator" aria-hidden="true">·</span> <span><strong>How</strong> {role} — {esc(context)}</span></p>'
    detail = f'<details class="contribution-detail"><summary>Details &amp; evidence</summary><div><p>{esc(record["body"])}</p>{facts}{learning}{mentions}</div></details>'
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
stats = [(len(speaking), 'speaking & workshop records'), (len({r['host'] for r in speaking}), 'host groups & event series'), (photo_count, 'photos & posters'), (mention_count, 'linked mentions & recaps')]
impact = '<div class="impact-grid">' + ''.join(f'<div><strong>{n}</strong><span>{label}</span></div>' for n,label in stats) + '</div>'
directory = '<details class="community-directory" id="community-sources"><summary>Explore the community event archives</summary><div class="community-source-grid">' + ''.join(f'<a href="{esc(c["archive"],quote=True)}"><strong>{esc(c["name"])}</strong><span>{esc(c["note"])}</span></a>' for c in data.get('communities',[])) + '</div></details>'
tabs = [('speaking','Speaking & workshops','speaking-history'),('leadership','Indore co-lead','indore-leadership'),('code','Code contributions','code'),('resources','Articles & learning','learning-resources')]
tablist = '<nav class="contribution-tabs" role="tablist" aria-label="Contribution categories">' + ''.join(f'<a href="#{pid}" role="tab" id="tab-{key}" aria-controls="{pid}" aria-selected="{str(key=="speaking").lower()}" tabindex="{0 if key=="speaking" else -1}">{esc(label)}<span>{sum(r["tab"]==key for r in records)}</span></a>' for key,label,pid in tabs) + '</nav>'
panels = render_panel('speaking','Speaking & workshops','speaking-history','Talks, technical workshops, community hosting and teaching sessions, grouped by year and host. Scan when, where and how I contributed. Open Details &amp; evidence for concepts, collaborators and public feedback.')
leadership = data['indoreLeadership']
photo = leadership['photo']
feature = f'''<div class="indore-lead-feature"><figure><a href="{esc(photo['src'],quote=True)}"><img src="{esc(photo['src'],quote=True)}" alt="{esc(photo['alt'],quote=True)}" loading="lazy" decoding="async" width="800" height="600"></a><figcaption>{esc(photo['caption'])} <a href="{esc(photo['source'],quote=True)}">Original photo &amp; recap</a></figcaption></figure><div><p class="section-label">COMMUNITY LEADERSHIP</p><h3>Co-leading AWS User Group Indore.</h3><p>As co-leader and co-organizer alongside Suyog Mittal, I help bring AWS learning to the Indore community: the 2026 relaunch, practical workshops and an eight-week Solutions Architect Associate study program.</p><div class="links"><a href="{esc(leadership['organizerSource'],quote=True)}">Organizing-team announcement</a><a href="https://www.awsugindore.in/">AWS UG Indore website</a><a href="{esc(leadership['instagram'],quote=True)}">Instagram · @awsugindore</a><a href="{esc(leadership['reel'],quote=True)}">Watch the relaunch reel</a><a href="https://www.youtube.com/playlist?list=PLMIo9wW6ySrA">Bootcamp recordings</a></div><p class="byline">As of 29 November 2026: 2 relaunch-day event listings; 8 bootcamp sessions, with 3 completed and 5 scheduled. Three published bootcamp talks are presented by Shashank Chinchli; concepts and walkthroughs appear in the speaking tab. These are event listings, not audience or attendance totals.</p></div></div>'''
lead_panel = render_panel('leadership','AWS UG Indore co-leader & co-organizer','indore-leadership','The 2026 relaunch and documented event schedule, arranged by year. Presenter credits are listed separately from my organizing role. Upcoming sessions retain their scheduled status; the bootcamp program also appears in learning resources.')
lead_panel = lead_panel.replace('<div class="archive-controls">',feature+'<div class="archive-controls">',1)
panels += lead_panel
panels += render_panel('code','AWS code contributions','code','AWS and Strands SDK fixes, samples and documentation proposals. Status labels distinguish merged work from open or closed proposals. The 13 Strands pull requests include 5 merged and 8 open, recorded on 28 November 2026.')
panels += render_panel('resources','Articles, tutorials & learning initiatives','learning-resources','Published architecture articles, independent video tutorials and community learning programs. Speaking engagements and code proposals have their own tabs. <a href="/blog/">Browse the blog</a> or <a href="https://www.youtube.com/playlist?list=PLMIo9wW6ySrA">watch the Indore SAA-C03 playlist</a>.')
section = f'''<section class="block alt" aria-labelledby="h-record"><div class="container">
<div class="impact-heading"><p class="section-label">ON STAGE · WITH THE COMMUNITY</p><h2 id="h-record">Knowledge shared.<br>Conversations started.</h2><p>Sessions across AWS User Groups, community events and developer conferences.</p></div>{impact}<p class="impact-note">Counts reflect documented records, not unique events or audience totals. Individual bootcamp weeks and broader programs may appear separately. Feedback is summarized from linked public sources.</p>{tablist}<noscript><style>.archive-panel[hidden]{{display:block!important}}.contribution-tabs a{{display:inline-flex!important}}</style><p>JavaScript is disabled; all four archives are shown below.</p></noscript>{panels}{directory}<a id="leadership" href="#indore-leadership">Explore Indore leadership</a><p class="byline mt-4">Speaking evidence reviewed {data['updated']}. Dates and session times retain their source precision; times appear only where documented. Photographs, mentions and comments link to their original sources. Code status dates are preserved in the code tab.</p></div></section>'''
page = ROOT / 'aws-community/index.html'
s = page.read_text()
start = s.index('<section class="block alt" aria-labelledby="h-record">')
end = s.index('<section id="speaker"', start)
s = s[:start] + section + s[end:]
s = re.sub(r'/css/community.css\?v=[^\"]+', '/css/community.css?v=20261129d', s)
s = re.sub(r'/js/community.js\?v=[^\"]+', '/js/community.js?v=20261129d', s)
s = s.replace('AWS contributions.<br>Year by year.', 'Speaking &amp; workshops.<br>Year by year.')
s = s.replace('A dated record of my AWS community leadership, teaching, speaking, published architecture, and open-source work.', 'Talks, workshops and community hosting, with session topics, photos and public mentions. Explore code contributions and learning resources in their own tabs.')
s = s.replace('Records through 28 November 2026', 'Speaking archive reviewed 29 November 2026')
page.write_text(link_sources(s))
print(f'Rendered {len(records)} records across 4 tabs; {len(speaking)} speaking records, {photo_count} photos, {mention_count} public mentions.')
