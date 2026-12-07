"""Build a complete edition in a fresh directory, then switch the local output."""
from collections import Counter
from datetime import datetime, timezone
from email.utils import format_datetime
from itertools import zip_longest
from math import ceil
import re
import shutil
from uuid import uuid4
from urllib.parse import urlencode
from xml.etree import ElementTree as ET
from front_page import front, subscription
from journal import (ROOT, Edition, assets, author_url, band, base, brand, cfg, cities, city_grid,
                     city_url, esc, feed, grid, headline, image, intro, link, origin, photos, post,
                     read, table, meta, tag_url, tags, topic_nav, topic_url, topics)

incoming=ROOT/'.release'/('build-'+uuid4().hex[:10])
incoming.mkdir(parents=True)
edition=Edition(incoming)
page=edition.page
stamp=cfg['date']

topic_groups={k:[] for k in topics}
by_slug={}
def editorial_format(label):
    """Use a short reader-facing vocabulary across independently written desks."""
    word=label.lower()
    rules=[('Вопрос и ответ',('вопрос','ответ')),('Сравнение',('сравнен','три решения')),
           ('Чек-лист',('чек-лист','памятк','шот-лист','приёмк')),('Сценарий',('сценар','маршрут','репетиц','закулис')),
           ('Мастер-класс',('мастер','практикум','упражнен','этюд','рецепт')),
           ('Инструкция',('инструкц','пошагов','шаблон','алгоритм','план','схема')),
           ('Гид',('гид','руководство','атлас','словар','календарь'))]
    return next((name for name,words in rules if any(w in word for w in words)),'Разбор')

for file in sorted((ROOT/'content').glob('flowers-*.json')):
    for a in read(file):
        slug=a['slug']
        assert re.fullmatch(r'[a-z0-9-]+',slug) and slug not in by_slug,(file,slug)
        assert a['tags'] and set(a['tags'])<=set(tags),slug
        assert a['visual'] in photos,(slug,a['visual'])
        assert not a.get('city') or a['city'] in cities,slug
        a.setdefault('published',stamp)
        a.setdefault('updated',a['published'])
        a['kind']=editorial_format(a['kind'])
        assert datetime.fromisoformat(a['published'])<=datetime.fromisoformat(a['updated']),slug
        by_slug[slug]=a
        topic_groups[a['topic']].append(a)
for key, slugs in read(ROOT/'content/art-direction.json').items():
    if key not in photos:
        continue
    for slug in slugs:
        a=by_slug[slug]
        if a['visual']!=key:
            a['detail_photo']=a['visual']
            a['visual']=key
# Interleave topics so each archive page represents the full editorial range.
stories=[a for group in zip_longest(*topic_groups.values()) for a in group if a]
# Keep the lead story discoverable in the archive without repeating its cover on the front page.
featured=by_slug['piony-v-bukete']
stories.remove(featured)
stories.insert(min(12,len(stories)),featured)
stories.sort(key=lambda item:item['published'],reverse=True)
city_counts=Counter(a.get('city') for a in stories)
blog_trail=[(brand,'/'),('Журнал',base)]
dest=incoming/assets.strip('/')
dest.mkdir(parents=True)
for name in ('florist.js','mark.svg'):
    shutil.copyfile(ROOT/'assets'/name,dest/name)
for name in ('floral','liquid'):
    shutil.copytree(ROOT/'assets'/name,dest/name)

def trail(name,path):
    return blog_trail+[(name,path)]

def write_xml(node,path):
    ET.ElementTree(node).write(path,encoding='utf-8',xml_declaration=True)

def child(parent,name,value):
    ET.SubElement(parent,name).text=value

def rss_and_maps():
    names=('sitemap-host.xml',base.strip('/')+'/sitemap.xml')
    for in_blog,filename in zip((False,True),names):
        root=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
        for path in sorted(p for p in edition.pages if p.startswith(base)==in_blog):
            url=ET.SubElement(root,'url')
            child(url,'loc',origin+path)
            article_slug=path.removeprefix(base).strip('/')
            child(url,'lastmod',by_slug[article_slug]['updated'] if path.startswith(base) and article_slug in by_slug else stamp)
        write_xml(root,incoming/filename)
    idx=ET.Element('sitemapindex',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for name in names:child(ET.SubElement(idx,'sitemap'),'loc',origin+'/'+name)
    write_xml(idx,incoming/'sitemap.xml')
    (incoming/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {origin}/sitemap.xml\n',encoding='utf-8')
    rss=ET.Element('rss',version='2.0');channel=ET.SubElement(rss,'channel')
    for key,val in [('title','Цветочный журнал «Ветка»'),('link',origin+base),('description','Цветы, букеты и городские истории'),('language','ru')]:child(channel,key,val)
    for a in stories:
        pubdate=format_datetime(datetime.fromisoformat(a['published']).replace(tzinfo=timezone.utc))
        item=ET.SubElement(channel,'item')
        for key,val in [('title',a['title']),('link',origin+post(a)),('guid',origin+post(a)),('description',a['lead']),('pubDate',pubdate),('category',topics[a['topic']][0])]:child(item,key,val)
    write_xml(rss,incoming/feed.strip('/'))

def archive_url(n,root=base):
    return root if n==1 else root+f'page/{n}/'

def pager(n,total,root=base):
    cursors=sorted({1,total,*range(max(1,n-2),min(total,n+2)+1)})
    items=[]
    if n>1:items.append(link(archive_url(n-1,root),'Назад'))
    for i,k in enumerate(cursors):
        if i and k-cursors[i-1]>1:items.append('<span aria-hidden="true">…</span>')
        items.append(f'<strong aria-current="page">{k}</strong>' if k==n else link(archive_url(k,root),str(k)))
    if n<total:items.append(link(archive_url(n+1,root),'Дальше'))
    return '<nav aria-label="Страницы архива" class="pager">'+''.join(items)+'</nav>'

def story_page(a):
    url=post(a); topic=a['topic']; tname=topics[topic][0]; visual=a['visual']; info=photos[visual]
    words=len(re.findall(r'\S+',' '.join(str(x) for s in a['sections'] for x in s['p'])))
    read_time=max(1,ceil(words/190))
    pretty_date=datetime.fromisoformat(a['published']).strftime('%d.%m.%Y')
    contents=[];toc=[]
    for i,s in enumerate(a['sections'],1):
        anchor='section-'+str(i)
        toc.append(link('#'+anchor,s['h']))
        body=''.join('<p>'+esc(p)+'</p>' for p in s['p'])
        if s.get('list'):body+='<ul>'+''.join('<li>'+esc(p)+'</li>' for p in s['list'])+'</ul>'
        if s.get('table'):body+=table(s['table'])
        if i==2 and a.get('detail_photo') and topic in ('wedding','studio','palette','atlas','order'):
            detail=a['detail_photo']
            body+='<figure class="smallart">'+image(detail,'story')+'<figcaption>'+esc(photos[detail]['alt'])+'</figcaption></figure>'
        if i==1 and a.get('palette'):
            body+='<figure class="colorstudy"><div class="colors">'+''.join(f'<span style="background:{esc(raw)}"></span>' for raw,_ in a['palette'])+'</div><figcaption>Палитра слева направо: '+', '.join(esc(name.lower()) for _,name in a['palette'])+'.</figcaption></figure>'
        contents.append(f'<section id="{anchor}"><h2>{esc(s["h"])}</h2>{body}</section>')
    hero_image=image(visual,'hero',False).replace('<img ', '<img data-glisse-backdrop ',1)
    head=f'<header class="storyhead"><div class="story-cover"><figure>{hero_image}<figcaption>{esc(info["alt"])}</figcaption></figure></div><div class="story-heading surface"><div data-glass-material="regular" aria-hidden="true"></div><div class="meta">{link(topic_url(topic),tname)}<span class="sep"></span>{esc(a["kind"])}</div><h1>{esc(a["title"])}</h1><p class="summary">{esc(a["lead"])}</p><div class="byline">{link(author_url,cfg["author"])}<time datetime="{a["published"]}">{pretty_date}</time><span>{read_time} мин чтения</span></div></div></header>'
    foot='<aside class="tip"><strong>На заметку</strong><p>'+esc(a['tip'])+'</p></aside>'
    if a.get('source'):
        name,src=a['source']
        foot+='<p class="credit">Источник: '+link(src,name)+'</p>'
    foot+='<div class="chips">'+''.join(link(tag_url(k),tags[k],'chip') for k in a['tags'])+'</div>'
    if a.get('city'):foot+='<p>'+link(city_url(a['city']),'Материалы для города '+cities[a['city']])+'</p>'
    pool=[o for o in stories if o!=a]
    def relevance(o):
        return (2*len(set(o['tags'])&set(a['tags'])) + (o['topic']==topic)*3 + (bool(a.get('city')) and o.get('city')==a.get('city'))*3)
    related=sorted(pool,key=relevance,reverse=True)
    near=next(o for o in related if o['topic']==topic)
    cross=next(o for o in related if o['topic']!=topic and o['visual']!=near['visual'])
    tail='<section class="sect">'+headline('Читайте также')+grid([near,cross])+'</section>'
    if topic in ('order','gifts','wedding','city','palette','studio','atlas'):
        params={}
        if a.get('city'):params['city']=a['city']
        if visual in {'peony','tulip','rose','ranunculus','carnation','iris'}:params['flower']=visual
        if a.get('palette'):params['tones']=', '.join(v for _,v in a['palette'])
        target='/catalog/'+('?' + urlencode(params) if params else '')
        foot+='<p class="buttonline">'+link(target+'#brief','Составить пожелания к букету','btn')+'</p>'
    page(url,a['title'],a['lead'],'<article>'+head+'<div class="storygrid"><aside class="toc"><strong>В этой статье</strong><nav aria-label="Оглавление">'+''.join(toc)+'</nav></aside><div class="reading">' + ''.join(contents)+foot+'</div></div></article>'+tail,blog_trail+[(tname,topic_url(topic)),(a['title'],url)],article=a)

def journal_index():
    shortnav='<nav class="topicbar" aria-label="Популярные рубрики">'+''.join(link(topic_url(k),topics[k][0]) for k in ('atlas','care','studio','gifts','city'))+link(base+'topics/','Все рубрики · '+str(len(topics)))+'</nav>'
    size=12;n_pages=ceil(len(stories)/size)
    for n in range(1,n_pages+1):
        start=(n-1)*size; batch=stories[start:start+size]
        title='Цветочный журнал' if n==1 else f'Архив журнала · страница {n}'
        if n==1:
            body=front(by_slug,topic_groups,len(stories))
        else:body=intro(title,'Выберите статью или откройте рубрику, чтобы читать о конкретной теме.')+shortnav
        archive_class='container archive-section sect' if n==1 else 'sect'
        body+=f'<section class="{archive_class}" id="articles">'+headline('Все материалы',f'<small>{start+1}–{start+len(batch)} из {len(stories)}</small>')+grid(batch)+pager(n,n_pages)+'</section>'
        if n==1:body+=subscription()
        page(archive_url(n),title,'Гиды по выбору и уходу, мастерская флориста, городские истории и каталог материалов.' if n==1 else f'Материалы {start+1}–{start+len(batch)} из архива цветочного журнала.',body,None if n==1 else trail(title,archive_url(n)),image_key='peony')
    tp=base+'topics/'
    body=intro('Рубрики журнала','Выберите задачу: найти цветок, подготовить подарок, оформить заказ или устроить букет дома.')
    body+='<div class="topicdirectory">'+''.join(f'<a class="citytile" href="{topic_url(k)}"><b>{esc(v[0])}</b><span>{esc(v[1])}</span><small>{len(topic_groups[k])} материалов</small></a>' for k,v in topics.items())+'</div>'
    page(tp,'Рубрики журнала','Все тематические разделы цветочного журнала.',body,trail('Рубрики',tp))
    for k,(title,lead) in topics.items():
        path=topic_url(k);body=intro(title,lead)
        if k=='city':body+=city_grid(city_counts)
        body+='<section class="sect">'+headline('Материалы рубрики',link(tp,'Все рубрики'))+grid(topic_groups[k])+'</section>'
        page(path,title,lead,body,trail(title,path),image_key=topic_groups[k][0]['visual'])
    for k,name in tags.items():
        items=[a for a in stories if k in a['tags']]
        root=tag_url(k);lead='Статьи из разных рубрик по теме «'+name+'».'
        total=ceil(len(items)/12)
        for n in range(1,total+1):
            path=archive_url(n,root)
            subset=items[(n-1)*12:n*12]
            title=name if n==1 else f'{name} · страница {n}'
            crumbs=trail(name,root) if n==1 else trail(name,root)+[(f'Страница {n}',path)]
            body=intro(title,lead)+grid(subset)+(pager(n,total,root) if total>1 else '')
            page(path,title,lead,body,crumbs,image_key=subset[0]['visual'])
    for k,name in cities.items():
        items=[a for a in stories if a.get('city')==k];path=city_url(k)
        desc={'moscow':'Вручение в офисе, у проходной и в дороге. Как передать цветы на расстоянии и согласовать точку встречи.','petersburg':'Встречи в городе, дорога до адресата и букеты для мероприятий. Практические разборы передачи.','kazan':'Семейные встречи, праздники и маршруты вручения. Какие детали согласовать с получателем.'}[k]
        page(path,'Цветы в городе · '+name,desc,intro(name,desc)+grid(items)+'<p class="buttonline">'+link('/catalog/?city='+k+'#brief','Подготовить пожелания к букету','btn')+'</p>',trail(name,path),image_key='door')
    path=base+'cities/'
    page(path,'Города','Городские издания цветочного журнала.',intro('Городские истории','Откройте подборку для своего города. В каждом материале — отдельная ситуация вручения.')+city_grid(city_counts),trail('Города',path),image_key='door')

def utility_pages():
    path=base+'about/'
    desc='Кто выпускает цветочный журнал и как готовятся материалы.'
    body=intro('О редакции','«Ветка» — демонстрационный проект цветочной сети с журналом для покупателей в разных городах.')
    body+='<div class="utility"><h2>Как устроен журнал</h2><p>В атласе разбираем особенности срезанных цветов. В мастерской показываем приёмы на конкретных примерах. В городских материалах обсуждаем передачу букета в разных обстоятельствах.</p><h2>Авторы и иллюстрации</h2><p>Материалы и иллюстрации подготовлены с помощью ИИ для испытания редакционного модуля. У рекомендаций по уходу указаны профильные источники там, где они использованы. Иллюстрации передают тему и настроение публикаций. Букет в магазине может выглядеть иначе.</p><h2 id="contacts">Обратная связь</h2><p>Замечания по стенду можно передать владельцу через тот канал, в котором вы получили ссылку. Демонстрационный каталог позволяет сохранить пожелания к букету в файл. Заказы и платежи через него не оформляются.</p>'+link(author_url,'Публикации редакции')+'</div>'
    page(path,'О редакции',desc,body,trail('О редакции',path))
    page(author_url,cfg['author'],'Авторы цветочного журнала и их публикации.',intro(cfg['author'],'Коллективная подпись демонстрационного выпуска. В подборках собраны разборы, инструкции, сценарии и ответы на вопросы покупателей.')+link(path,'О подготовке текстов и иллюстраций')+'<section class="sect">'+headline('Публикации редакции',link(base+'search/','Все статьи'))+grid(stories[:6])+'</section>',trail('Авторы',author_url))
    path=base+'subscribe/'
    desc='Новые публикации журнала доступны в открытой RSS-ленте.'
    page(path,'Подписка по RSS',desc,intro('Подписка по RSS',desc)+'<div class="utility"><h2>Добавить в свою читалку</h2><p>Скопируйте адрес и вставьте в поле добавления ленты в RSS-приложении. При обновлении появятся новые публикации.</p><label>Адрес ленты<input id="rss-address" readonly value="'+origin+feed+'"></label><div class="feed-copy" data-feed-copy></div><p>'+link(feed,'Открыть RSS','btn')+'</p></div>',trail('Подписка',path))
    path=base+'search/'
    hits=[]
    for a in stories:
        terms=' '.join([a['title'],a['lead'],a['kind'],topics[a['topic']][0],cities.get(a.get('city'),''),*(tags[t] for t in a['tags'])])
        hits.append(f'<article class="hit" data-search-text="{esc(terms)}" data-topic="{a["topic"]}" data-kind="{esc(a["kind"])}" data-city="{a.get("city","")}">{meta(a)}<h2>{link(post(a),a["title"])}</h2></article>')
    filters='<div class="searchfilters"><label>Рубрика<select id="filter-topic"><option value="">Все рубрики</option>'+''.join(f'<option value="{k}">{esc(v[0])}</option>' for k,v in topics.items())+'</select></label><label>Формат<select id="filter-kind"><option value="">Все форматы</option>'+''.join(f'<option>{esc(v)}</option>' for v in sorted({a['kind'] for a in stories}))+'</select></label><label>Город<select id="filter-city"><option value="">Все города</option>'+''.join(f'<option value="{k}">{esc(v)}</option>' for k,v in cities.items())+'</select></label><button type="button" id="clear-search">Сбросить</button></div>'
    page(path,'Поиск по журналу','Поиск статей по теме, цветку, формату и городу.',intro('Поиск по журналу','Введите название цветка, тему или город.')+'<div data-search class="searchform"><label for="search">Найти статью</label><input id="search" type="search" placeholder="Например, пионы или Казань">'+filters+'</div><p class="note" id="search-count" role="status">Материалов: '+str(len(stories))+'</p>'+''.join(hits),trail('Поиск',path),script=True,exclude=True)

def shop():
    cat='/catalog/'
    home='<section class="homehero"><div class="homecopy"><span class="eyebrow">Цветочный магазин «Ветка»</span><h1>Букеты для ваших встреч</h1><p>Смотрите цветочные сочетания, выбирайте идеи в журнале и сохраняйте пожелания для флориста.</p><div class="actions">'+link(cat,'Смотреть букеты','btn')+link(base,'Цветочный журнал')+'</div></div><div class="fphoto">'+image('bouquet','hero',False)+'</div></section>'
    home+='<section class="sect">'+headline('Выберите город')+city_grid(city_counts)+'</section><section class="sect">'+headline('Из журнала',link(base,'Все материалы'))+grid([by_slug['piony-v-bukete'],by_slug['odna-palitra'],by_slug['buket-privezli-domoy']])+'</section>'
    page('/','Цветочный магазин «Ветка»','Демонстрационная цветочная сеть: букеты, цветочный журнал и городские подборки.',home)
    options=[('peony','Пионы в одной гамме','Крупные мягкие головки и выразительный круглый силуэт.','piony-v-bukete'),('tulip','Тюльпаны на длинных стеблях','Лёгкий силуэт для вытянутой вазы и весенней палитры.','tyulpany-v-vaze'),('rose','Сборный букет с розами','Несколько уровней, округлые головки и мягкие переходы цвета.','roza-odnogolovaya-ili-kustovaya'),('ranunculus','Ранункулюсы','Многослойные лепестки и компактная форма для камерного подарка.','ranunkulyus-vmesto-piona'),('carnation','Гвоздики в монохроме','Фактурные лепестки и близкие оттенки в одной композиции.','gvozdika-dlya-monobuketa'),('iris','Ирисы с зеленью','Графичный силуэт и прохладная гамма для яркого акцента.','iris-v-kompozicii')]
    body=intro('Каталог букетов','Шесть примеров для разговора с флористом. Выберите композицию и сохраните пожелания для своего города.')
    body+='<div class="grid">'+''.join(f'<article class="card">{image(key)}<h2>{esc(name)}</h2><p>{esc(desc)}</p><p>{link(post(by_slug[slug]),"Читать о цветке")}</p></article>' for key,name,desc,slug in options)+'</div>'
    body+='<form id="brief" class="brief" data-brief><h2>Пожелания к букету</h2><p>Сохраните детали в текстовый файл. Они останутся у вас на устройстве.</p><label for="city">Город</label><select id="city" name="city">'+''.join(f'<option data-code="{k}">{esc(v)}</option>' for k,v in cities.items())+'</select><label for="bouquet">Композиция</label><select id="bouquet" name="bouquet">'+''.join(f'<option data-flower="{esc(v[0])}">{esc(v[1])}</option>' for v in options)+'</select><label for="note">Оттенки, размер и повод</label><textarea id="note" name="note" maxlength="500"></textarea><p><button hidden class="btn" type="submit">Скачать пожелания</button> <output role="status"></output></p><noscript>Включите JavaScript для сохранения файла или скопируйте пожелания вручную.</noscript></form>'
    page(cat,'Каталог букетов','Композиции, подходящие случаи и форма пожеланий к букету.',body,[(brand,'/'),('Каталог',cat)],script=True)
    page('/404.html','Страница не найдена','Поиск по цветочному журналу.',intro('Страница не найдена','Проверьте адрес или поищите статью в журнале.')+link(base+'search/','Найти материал','btn'))

shop()
journal_index()
for story in stories:story_page(story)
utility_pages()
rss_and_maps()
assert all(a.get('sections') and (incoming/post(a).strip('/')/'index.html').is_file() for a in stories)
output=ROOT/'dist'
previous=ROOT/'.release'/('local-'+uuid4().hex[:10])
if output.exists():output.rename(previous)
try:
    incoming.rename(output)
except OSError:
    if previous.exists():previous.rename(output)
    raise
print(f'{len(stories)} articles, {len(topics)} topics, {len(edition.pages)} sitemap URLs.')
