"""Rendering primitives shared by this installation's shop and journal."""
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

cfg = read(ROOT/'site.json')
base = cfg['base']
origin = cfg['origin'].rstrip('/')
brand = cfg['name']
topics, cities, tags = cfg['topics'], cfg['cities'], cfg['tags']
assert re.fullmatch(r'/(?:[a-z0-9-]+/)+', base)
assets = base+'assets/'
feed = base+'feed.xml'
author_url = base+'author/redakciya/'
photo_dir = ROOT/'assets/floral'
photos = read(photo_dir/'photos.json')
supplement=photo_dir/'supplement.json'
if supplement.is_file():
    photos.update(read(supplement))

def esc(value):
    return escape(str(value), quote=True)

def link(url, label, cls=''):
    return f'<a class="{esc(cls)}" href="{esc(url)}">{esc(label)}</a>'

def post(a):
    return base+a['slug']+'/'

def topic_url(key):
    return base+'topic/'+key+'/'

def city_url(key):
    return base+'city/'+key+'/'

def tag_url(key):
    return base+'tag/'+key+'/'

def photo_url(key):
    return assets+'floral/'+key+'.webp'

def image(key, mode='card', lazy=True):
    path=photo_url(key)
    info=photos[key]
    widths=[w for w in (480,720) if (photo_dir/f'{key}-{w}.webp').exists()]
    variants=[f'{assets}floral/{key}-{w}.webp {w}w' for w in widths]
    variants.append(path+' 1536w')
    sizes={'card':'(max-width:600px) 94vw, (max-width:900px) 46vw, 32vw','hero':'(max-width:800px) 94vw, 53vw','story':'(max-width:850px) 94vw, 790px'}[mode]
    priority=' loading="lazy"' if lazy else ' fetchpriority="high"'
    return f'<img src="{path}" srcset="{", ".join(variants)}" sizes="{sizes}" width="1536" height="1024" alt="{esc(info["alt"])}"{priority}>'

def meta(a):
    return f'<div class="meta">{link(topic_url(a["topic"]),topics[a["topic"]][0])}<span class="sep"></span><span class="light">{esc(a["kind"])}</span></div>'

def grid(items):
    cards=[]
    for a in items:
        url=post(a)
        cards.append(f'<article class="card"><a href="{url}" tabindex="-1" aria-hidden="true">{image(a["visual"])}</a>{meta(a)}<h3>{link(url,a["title"])}</h3></article>')
    return '<div class="grid">'+''.join(cards)+'</div>'

def intro(title, lead):
    return f'<header class="pagehead"><h1>{esc(title)}</h1><p class="summary">{esc(lead)}</p></header>'

def topic_nav(active=None):
    items=[(None,'Все статьи',base)]+[(k,v[0],topic_url(k)) for k,v in topics.items()]
    return '<nav class="topicbar" aria-label="Рубрики">'+''.join(link(url,name,'active' if k==active else '') for k,name,url in items)+'</nav>'

def city_grid(counts):
    return '<div class="citygrid">'+''.join(f'<a class="citytile" href="{city_url(k)}"><b>{esc(name)}</b><span>Городские истории · {counts[k]}</span></a>' for k,name in cities.items())+'</div>'

def headline(title, right=''):
    return f'<div class="secthead"><h2>{esc(title)}</h2>{right}</div>'

def band():
    return '<aside class="band"><div><h2>Журнал в вашей ленте</h2><p>Новые материалы об уходе, цветах и городских встречах.</p></div>'+link(base+'subscribe/','Подключить RSS','btn')+'</aside>'

def header(path):
    items = [(base, 'Журнал'), (topic_url('gifts'), 'Цветы в подарок'), (topic_url('care'), 'Уход'),
             (base+'topics/', 'Рубрики'), (base+'cities/', 'Города'), (base+'search/', 'Поиск')]
    nav = ''.join(f'<a href="{url}" class="nav-link"'
                  + (' aria-current="page"' if path == url else '') + f'>{label}</a>' for url, label in items)
    return (f'<header class="site-header"><a class="wordmark" href="/">{esc(brand)}</a>'
            f'<nav class="main-nav surface" aria-label="Основная навигация"><div data-glass-material="regular" aria-hidden="true"></div>{nav}</nav>'
            + link('/catalog/', 'Каталог букетов', 'pill-btn pill-outline') + '</header>')


def footer():
    groups = [[(base, 'Журнал'), (base+'topics/', 'Рубрики'), (base+'cities/', 'Города'), ('/catalog/', 'Каталог букетов')],
              [(base+'about/', 'Редакция'), (author_url, 'Авторы'), (base+'subscribe/', 'Подписка'), (feed, 'RSS')]]
    columns = ''.join('<ul class="footer-list">'+''.join('<li>'+link(u,n)+'</li>' for u,n in group)+'</ul>' for group in groups)
    return (f'<footer class="site-footer"><div><a class="footer-brand" href="/">{esc(brand)}</a>'
            f'<p class="footer-tagline">Цветочный журнал</p></div><nav class="footer-nav-cols" aria-label="Разделы сайта">{columns}</nav>'
            '<div class="footer-legal">Демонстрационный проект<br>'+link(base+'about/#contacts','Обратная связь')+'</div></footer>')


def table(rows):
    head=''.join('<th scope="col">'+esc(cell)+'</th>' for cell in rows[0])
    body=''.join('<tr>'+''.join('<td>'+esc(cell)+'</td>' for cell in row)+'</tr>' for row in rows[1:])
    return '<div class="tablewrap"><table><thead><tr>'+head+'</tr></thead><tbody>'+body+'</tbody></table></div>'

def breadcrumbs(trail):
    items=''.join(link(p,n) for n,p in trail[:-1])+f'<span aria-current="page">{esc(trail[-1][0])}</span>'
    schema={'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i,'name':n,'item':origin+p} for i,(n,p) in enumerate(trail,1)]}
    return '<nav aria-label="Хлебные крошки" class="crumb">'+items+'</nav>',schema

class Edition:
    def __init__(self,out):
        self.out=out
        self.pages=set()

    def page(self,path,title,desc,body,trail=None,article=None,image_key='bouquet',script=False,exclude=False):
        url=origin+path
        filename=self.out/(path.strip('/')+'/index.html' if path!='/' else 'index.html')
        error=path=='/404.html'
        if error: filename=self.out/'404.html'
        assert not filename.exists(), path
        if not exclude and not error:self.pages.add(path)
        filename.parent.mkdir(parents=True,exist_ok=True)
        graph=[]
        if trail:
            crumb,schema=breadcrumbs(trail);body=crumb+body;graph.append(schema)
        if article:
            image_key=article['visual']
            graph.append({'@type':'BlogPosting','headline':title,'description':desc,'image':origin+photo_url(image_key),'mainEntityOfPage':url,'datePublished':article['published'],'dateModified':article['updated'],'author':{'@type':'Organization','name':cfg['author'],'url':origin+author_url},'publisher':{'@type':'Organization','name':brand,'url':origin+'/'},'articleSection':topics[article['topic']][0],'inLanguage':'ru'})
        fulltitle=title+' — '+brand
        canonical='' if error else f'<link rel="canonical" href="{url}">'
        ld=json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=False).replace('<','\\u003c')
        js=f'<script defer src="{assets}florist.js"></script>' if script else ''
        robots='<meta name="robots" content="noindex,follow">' if exclude or error else ''
        if path == base:
            js += f'<script defer src="{assets}liquid/rails.js"></script>'
        main_class = '' if path == base else ' class="container interior"'
        filename.write_text(f'''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(fulltitle)}</title><meta name="description" content="{esc(desc)}">{canonical}{robots}<link rel="icon" href="{assets}mark.svg"><link rel="stylesheet" href="{assets}liquid/fonts.css"><link rel="stylesheet" href="{assets}liquid/layout.css"><link rel="stylesheet" href="{assets}liquid/sections.css"><link rel="alternate" type="application/rss+xml" title="Цветочный журнал" href="{feed}"><meta property="og:locale" content="ru_RU"><meta property="og:title" content="{esc(fulltitle)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:type" content="{'article' if article else 'website'}"><meta property="og:url" content="{url}"><meta property="og:image" content="{origin+photo_url(image_key)}"><script type="application/ld+json">{ld}</script><script type="module" src="{assets}liquid/glisse.js"></script>{js}</head><body id="top" data-theme="light"><a class="skip" href="#main">К содержанию</a>{header(path)}<main id="main"{main_class}>{body}</main>{footer()}</body></html>''',encoding='utf-8')
