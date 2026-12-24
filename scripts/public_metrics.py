"""Derive public output metrics from the source-linked contribution archive."""
from datetime import datetime
from html import escape as esc
import re
REVIEWED = '2026-12-24'
REVIEWED_LABEL = datetime.strptime(REVIEWED, '%Y-%m-%d').strftime('%-d %B %Y')

def metrics(records):
    sessions = [r for r in records if r['tab']=='speaking']
    writing = {r['links'][0][0] for r in records if r['category']=='Writing'}
    merged = [r for r in records if r['tab']=='code' and 'status merged' in r['role']]
    weeks = [r for r in records if r['tab']=='leadership' and re.search(r'SAA-C03 Week [1-8]:',r['title'])]
    return {'sessions':len(sessions),'articles':len(writing),'mergedPRs':len(merged),'programWeeks':len(weeks),'completedWeeks':sum(r['date']<=REVIEWED for r in weeks),'scheduledWeeks':sum(r['date']>REVIEWED for r in weeks)}

def metric_cards(records, route='/community/', css='impact-grid'):
    m=metrics(records)
    cards=[(m['mergedPRs'],'merged Strands pull requests','#code'),(m['sessions'],'technical session records','#speaking-history'),(m['articles'],'published technical articles','#learning-resources'),(m['programWeeks'],'weeks in the Indore study program','#indore-leadership')]
    return '<div class="'+css+'">'+''.join(f'<a href="{route}{anchor}"><strong>{n}</strong><span>{esc(label)}</span></a>' for n,label,anchor in cards)+'</div>'

def annual_metrics(records):
    years=sorted({r['date'][:4] for r in records},reverse=True)
    rows=''
    for year in years:
        rs=[r for r in records if r['date'].startswith(year)]
        vals=[sum(r['tab']=='speaking' for r in rs),len({r['links'][0][0] for r in rs if r['category']=='Writing'}),sum(r['tab']=='code' and 'status merged' in r['role'] for r in rs),sum(r['tab']=='leadership' and r['date']<=REVIEWED for r in rs),sum(r['tab']=='leadership' and r['date']>REVIEWED for r in rs)]
        rows+=f'<tr><th scope="row">{year}</th>'+''.join(f'<td>{n}</td>' for n in vals)+'</tr>'
    m=metrics(records)
    return f'''<details class="annual-metrics" id="metrics"><summary>Contributions by year</summary><div class="table-responsive"><table><caption>Documented public work, reviewed {REVIEWED_LABEL}</caption><thead><tr><th scope="col">Year</th><th scope="col">Sessions</th><th scope="col">Articles</th><th scope="col">Merged PRs</th><th scope="col">Organized event listings</th><th scope="col">Scheduled listings</th></tr></thead><tbody>{rows}</tbody></table></div><p>Session counts include documented talks, workshops and teaching entries; they are not unique-event or attendance totals. Presenting and organizing can refer to the same event. Article counts use unique linked publications. Merged contributions are confirmed Strands pull requests. The Indore program has {m['completedWeeks']} past and {m['scheduledWeeks']} scheduled weekly sessions.</p></details>'''
