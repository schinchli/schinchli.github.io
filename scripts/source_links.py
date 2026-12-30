"""Keep portfolio images linked to their sources and open every page link in a new tab."""
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
import json

ROOT = Path(__file__).resolve().parents[1]

def photo_sources():
    data = json.loads((ROOT / 'data/aws-contributions.json').read_text())
    sources = {p['src'].lstrip('/'): p['source'] for r in data['records'] for p in r.get('photos', [])}
    for record in data['records']:
        if record.get('thumbnail'):
            thumbnail = record['thumbnail']
            sources[thumbnail['src'].lstrip('/')] = thumbnail['source']
    p = data['indoreLeadership']['photo']
    sources[p['src'].lstrip('/')] = p['source']
    sources.update({'img/with-jeff-barr.jpg': 'https://www.instagram.com/p/DcFel3WNhsY/',
                    'img/shashank-chinchli.jpg': 'https://www.linkedin.com/in/shashankk/'})
    return sources

def opens_new_tab(url):
    """Every page link opens in a new tab; in-page anchors, mail and phone links stay put."""
    url = (url or '').strip()
    if not url or url.startswith('#'): return False
    return urlparse(url).scheme in {'', 'http', 'https'}

def start_tag(tag, attrs):
    return '<' + tag + ''.join(' ' + k + (f'="{escape(v,quote=True)}"' if v is not None else '') for k,v in attrs.items()) + '>'

class SourceLinks(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=False)
        self.html, self.sources = html, photo_sources()
        self.lines = [0]
        for line in html.splitlines(keepends=True): self.lines.append(self.lines[-1]+len(line))
        self.anchors, self.tags, self.edits = [], {}, []
    def character_offset(self):
        line,col = self.getpos()
        return self.lines[line-1]+col
    def handle_starttag(self, tag, attrs):
        offset = self.character_offset()
        attrs = dict(attrs)
        if tag == 'a':
            self.tags[offset] = [self.get_starttag_text(),attrs]
            self.anchors.append(offset)
        if tag != 'img': return
        source = self.sources.get(attrs.get('src','').lstrip('/'))
        if self.anchors:
            anchor = self.tags[self.anchors[-1]][1]
            # Card images (homepage .hc-media, blog .blog-media) open the same page as the card title;
            # the photo credit stays on the archive pages.
            is_card = bool({'hc-media','blog-media','yr-card'} & set((anchor.get('class') or '').split()))
            if source and not is_card: anchor['href'] = source
            if not is_card: anchor.setdefault('title','Open source in a new tab')
            anchor['target'] = '_blank'
            anchor['rel'] = ' '.join(sorted(set((anchor.get('rel') or '').split()) | {'noopener','noreferrer'}))
        elif source:
            label = 'View LinkedIn profile in a new tab' if 'shashank-chinchli.jpg' in attrs.get('src','') else 'Open original source in a new tab'
            opening = start_tag('a',{'href':source,'target':'_blank','rel':'noopener noreferrer','title':label})
            raw = self.get_starttag_text()
            self.edits.append((offset,offset+len(raw),opening+raw+'</a>'))
    def handle_endtag(self, tag):
        if tag == 'a' and self.anchors: self.anchors.pop()
    def result(self):
        self.feed(self.html)
        for offset,(raw,attrs) in self.tags.items():
            if opens_new_tab(attrs.get('href','')):
                attrs['target'] = '_blank'
                attrs['rel'] = ' '.join(sorted(set((attrs.get('rel') or '').split()) | {'noopener','noreferrer'}))
            replacement = start_tag('a',attrs)
            if replacement != raw: self.edits.append((offset,offset+len(raw),replacement))
        result = self.html
        for start,end,value in sorted(self.edits,reverse=True):result = result[:start]+value+result[end:]
        return result

def link_sources(html):
    return SourceLinks(html).result()

if __name__ == '__main__':
    count = 0
    for path in ROOT.rglob('*.html'):
        if any(p in path.relative_to(ROOT).parts for p in ('node_modules','.git','graphify-out')):continue
        original = path.read_text()
        updated = link_sources(original)
        if updated != original:
            path.write_text(updated)
            count += 1
    print(f'Updated image/source links in {count} HTML pages.')
