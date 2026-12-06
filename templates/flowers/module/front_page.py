"""Journal front page and shared chrome from the Juice-1 editorial design."""
from html import escape

from journal import assets, base, cities, city_url, esc, feed, link, origin, post, topic_url, topics


PHOTOS = [
    (1536, 882, 'Флористы собирают букет с розовой космеей, маками и ромашками'),
    (1344, 1024, 'Розовые ранункулюсы в белой вазе на светлой ткани'),
    (1344, 1024, 'Оранжевые маки и ромашки в полосатой вазе'),
    (1344, 1024, 'Ветка розовой астильбы в узкой стеклянной бутылке'),
    (1536, 608, 'Красно-оранжевые лепестки тюльпана крупным планом'),
    (1024, 1463, 'Три гиацинта в кремовой вазе'),
]


def editorial_photo(index, sizes, element_id=''):
    w, h, alt = PHOTOS[index]
    prefix = f'{assets}edition/editorial-{index}-'
    variants = ', '.join(f'{prefix}{width}.webp {width}w' for width in (480, 960, w))
    extra = f' id="{element_id}"' if element_id else ''
    loading = 'fetchpriority="high"' if index == 0 else 'loading="lazy" decoding="async"'
    return (f'<img{extra} src="{prefix}{w}.webp" srcset="{variants}" sizes="{sizes}" '
            f'width="{w}" height="{h}" alt="{escape(alt)}" {loading}>')


def front(stories, groups, total):
    hero = stories['piony-v-bukete']
    cards = []
    for i, slug in enumerate(('buket-privezli-domoy', 'vaza-po-buketu', 'buket-s-odnoy-vetkoy'), 1):
        a = stories[slug]
        cards.append(f'<a href="{post(a)}" class="basics-card"><div class="basics-photo-wrap">'
                     + editorial_photo(i, '(max-width:700px) 94vw, 32vw')
                     + f'</div><p class="basics-caption">{esc(a["title"])}</p></a>')
    story = stories['palitra-dlya-vazy']
    topic_rows = ''.join(f'<li><a href="{topic_url(k)}" class="topic-row"><span class="topic-left">'
                         f'<span class="dot-badge" aria-hidden="true">•</span><span class="topic-title">{esc(v[0])}</span>'
                         f'</span><span class="topic-count">({len(groups[k])})</span></a></li>' for k, v in topics.items())
    city_links = ''.join(link(city_url(k), v, 'city-pill') for k, v in cities.items())
    return f'''
    <section aria-label="Цветочный журнал">
      <div class="hero-slogan-wrap" aria-hidden="true"><p class="hero-slogan">цвета, которые говорят сами за себя — цветочный журнал</p></div>
      <div class="container"><div class="hero-photo-frame">{editorial_photo(0, '(max-width:1440px) 96vw, 1376px')}</div>
        <h1 class="hero-title">Цветочный журнал</h1>
        <p class="hero-lead">{link(post(hero), hero['title'], 'text-link-underline')}. Какие бутоны раскроются к ужину, какие взять в подарок и что уточнить у флориста перед заказом.</p></div>
    </section>
    <section class="container basics-section" aria-labelledby="basics-heading">
      <h2 id="basics-heading" class="section-label">Основы</h2><div class="basics-grid">{''.join(cards)}</div></section>
    <div class="lettering-band" aria-hidden="true"><div class="band-photo-wrap">{editorial_photo(4, '100vw', 'band-parallax-img')}</div>
      <p class="band-lettering">букет цветов, которые говорят сами за себя</p></div>
    <section class="container story-section" aria-labelledby="story-title"><div class="story-grid">
      <div class="story-photo-wrap">{editorial_photo(5, '(max-width:700px) 94vw, 49vw', 'story-parallax-img')}</div>
      <div class="story-content"><div class="story-inner"><p class="story-label">{esc(topics[story['topic']][0])}</p>
      <h2 id="story-title" class="story-title">{esc(story['title'])}</h2><p class="story-body">{esc(story['lead'])}</p>
      {link(post(story), 'Читать', 'text-link-underline')}</div></div></div></section>
    <section class="container catalogue-section" aria-label="Рубрики и подписка"><div class="catalogue-layout">
      <ul class="topic-list">{topic_rows}</ul><aside class="catalogue-aside">
      <div class="subscribe-card"><p class="subscribe-heading">Подписаться на журнал<br>по RSS</p>
        <div class="form-group"><label for="feed-address" class="form-label">Адрес ленты</label>
        <input id="feed-address" class="form-input" readonly value="{esc(origin+feed)}"></div>
        {link(base+'subscribe/', 'Подключить RSS', 'btn-subscribe')}</div>
      <div class="cities-block" id="cities"><p class="cities-label">Выбрать город</p><div class="cities-pills">
      {link(base+'cities/', 'Все города', 'city-pill is-active')}{city_links}</div></div>
      <a href="#articles" class="archive-row"><span class="archive-left"><span class="dot-badge" aria-hidden="true">•</span>
      <span><span class="archive-title">Все материалы</span><span class="archive-meta">12 карточек на странице</span></span></span>
      <span class="archive-count">{total}</span></a>{link(feed,'Подписка по RSS','rss-link')}
      </aside></div></section>'''
