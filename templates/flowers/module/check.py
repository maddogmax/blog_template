"""Validate an entire static edition, including links only reachable through the archive."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
from xml.etree import ElementTree as ET
import argparse
import json

root=Path(__file__).resolve().parents[1]
out=root/'dist'
cfg=json.loads((root/'site.json').read_text('utf-8'))
base=cfg['base'];origin=cfg['origin']
articles=[a for file in (root/'content').glob('flowers-*.json') for a in json.loads(file.read_text(encoding='utf-8-sig'))]
expected={base+a['slug']+'/':a for a in articles}
class Page(HTMLParser):
    def __init__(self):
        super().__init__();self.links=[];self.ids=set();self.h1=0;self.canon=[];self.ld=False;self.schema=[];self.noindex=False;self.images=0;self.bodytext=[]
        self.titles=[];self.in_title=False;self.descriptions=[];self.og={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:
            assert a['id'] not in self.ids,a['id']
            self.ids.add(a['id'])
        self.h1+=tag=='h1'
        if tag=='title':
            self.in_title=True
            self.titles.append('')
        if tag=='meta' and a.get('name')=='description':self.descriptions.append(a.get('content',''))
        if tag=='meta' and a.get('property','').startswith('og:'):self.og[a['property']]=a.get('content','')
        if tag=='link' and a.get('rel')=='canonical':self.canon.append(a['href'])
        if tag=='meta' and a.get('name')=='robots' and 'noindex' in a.get('content',''):self.noindex=True
        for attr in ('href','src'):
            if a.get(attr):self.links.append(a[attr])
        if tag=='img' and a.get('src','').endswith('.webp'):
            assert a.get('alt') and a.get('width') and a.get('height'),a
            self.images+=1
            for s in a['srcset'].split(','):self.links.append(s.strip().split()[0])
        if tag=='script' and a.get('type')=='application/ld+json':self.ld=True
    def handle_data(self,data):
        if self.in_title:self.titles[-1]+=data
        if self.ld:self.schema+=json.loads(data)['@graph']
        elif data.strip():self.bodytext.append(data)
    def handle_endtag(self,tag):
        if tag=='title':self.in_title=False
        if tag=='script':self.ld=False

parser=argparse.ArgumentParser();parser.add_argument('--articles',type=int);parser.add_argument('--per-topic',type=int)
args=parser.parse_args()
assert len(expected)==len(articles)
if args.articles:assert len(articles)==args.articles,len(articles)
if args.per_topic:assert Counter(a['topic'] for a in articles)=={k:args.per_topic for k in cfg['topics']}
pages={}
for file in out.rglob('*.html'):
    path='/'+file.relative_to(out).as_posix().removesuffix('index.html')
    p=Page();p.feed(file.read_text('utf-8'));pages[path]=p
    assert p.h1==1,path
    assert len(p.titles)==1 and p.titles[0].strip(),path
    assert len(p.descriptions)==1 and p.descriptions[0].strip(),path
    assert p.og.get('og:url')==origin+path and p.og.get('og:title')==p.titles[0],path
    assert p.og.get('og:description')==p.descriptions[0],path
    if path!='/404.html':assert p.canon==[origin+path],path
    if path in expected:
        entity=next(s for s in p.schema if s['@type']=='BlogPosting')
        assert entity['mainEntityOfPage']==p.canon[0] and entity['description']==p.descriptions[0],path
        assert entity['image']==p.og['og:image'] and entity['author']['name']==cfg['author'],path
        for field in ('datePublished','dateModified'):
            assert entity[field],(path,field)
        assert entity['headline']==expected[path]['title'] and entity['image'].startswith(origin+base),path
        assert p.images>=1 and 'BreadcrumbList' in {s['@type'] for s in p.schema},path
        assert len(expected[path]['sections'])>=2 and all(s['p'] or s.get('table') or s.get('list') for s in expected[path]['sections']),path
        for s in expected[path]['sections']:assert s['h'] in p.bodytext,path
for path,p in pages.items():
    for link in p.links:
        u=urlsplit(link)
        if u.netloc or u.scheme:continue
        dest=unquote(u.path) or path
        assert dest in pages or (out/dest.lstrip('/')).is_file(),(path,link)
        if u.fragment:assert u.fragment in pages[dest].ids,(path,link)
seen=set();queue=['/']
while queue:
    path=queue.pop()
    if path in seen:continue
    seen.add(path)
    for link in pages[path].links:
        u=urlsplit(link)
        if not u.netloc and u.path in pages and u.path not in seen:queue.append(u.path)
assert seen==set(pages)-{'/404.html'},set(pages)-seen
assert pages[base+'search/'].noindex
mapped=set()
for child in ET.parse(out/'sitemap.xml').getroot():
    for url in ET.parse(out/urlsplit(child[0].text).path.lstrip('/')).getroot():
        assert url[0].text.startswith(origin+'/')
        mapped.add(urlsplit(url[0].text).path)
assert mapped=={k for k in seen if not pages[k].noindex}
feed=ET.parse(out/base.strip('/')/'feed.xml').findall('channel/item')
assert {urlsplit(node.findtext('link')).path for node in feed}==set(expected) and len(feed)==len(expected)
assert {k for k,v in pages.items() if any(s['@type']=='BlogPosting' for s in v.schema)}==set(expected)
for k in cfg['topics']:
    listed=set(pages[base+'topic/'+k+'/'].links)&set(expected)
    assert listed=={p for p,a in expected.items() if a['topic']==k},k
for tag in cfg['tags']:
    rootpath=base+'tag/'+tag+'/'
    listed=[link for url,p in pages.items() if url.startswith(rootpath) for link in set(p.links)&set(expected)]
    assert len(listed)==len(set(listed)),tag
    assert set(listed)=={p for p,a in expected.items() if tag in a['tags']},tag
archive_links=[p for p in pages if p==base or p.startswith(base+'page/')]
assert set(expected)=={link for path in archive_links for link in pages[path].links if link in expected}
print(f'OK: {len(expected)} articles, {len(cfg["topics"])} categories, {len(mapped)} sitemap URLs, {len(seen)} reachable HTML pages, RSS and responsive images.')
