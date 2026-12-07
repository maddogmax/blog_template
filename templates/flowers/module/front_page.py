"""Content bindings for the Liquid Glass journal cover."""
from string import Template
from journal import ROOT, assets, base, cities, city_url, esc, feed, link, origin, post, read, topic_url, topics

PHOTOS = read(ROOT / "assets/liquid/photos.json")
ALT = (
    "Розовый тюльпан на светлом фоне", "Светлые цветы в зелёной стеклянной вазе",
    "Ребёнок держит разноцветный букет", "Коралловые тюльпаны в кремовой вазе",
    "Бордовый цветок среди зелёной листвы", "Охапка длинных белых соцветий",
    "Розовые и сиреневые цветы в букете", "Высокая композиция с декоративными злаками",
    "Светлая ваза с жёлтыми цветами у окна", "Розовые лепестки и зелёные листья",
)
CITIES = Template("""<div class="cities-grid">
          <a href="$kazan" class="city-item">
            <div class="city-disc is-visible">
              <svg viewBox="0 0 220 220" aria-hidden="true">
                <circle cx="110" cy="110" r="110" fill="#8f8f8f"></circle>
              </svg>
              <span class="city-name">Казань</span>
            </div>
          </a>

          <a href="$petersburg" class="city-item">
            <div class="city-disc is-visible">
              <svg viewBox="0 0 220 220" aria-hidden="true">
                <circle cx="110" cy="110" r="109.5" fill="#ffffff" stroke="#8d8d8d" stroke-width="1"></circle>
              </svg>
              <span class="city-name">Санкт-Петербург</span>
            </div>
          </a>

          <a href="$moscow" class="city-item">
            <div class="city-disc is-visible">
              <svg viewBox="0 0 220 220" aria-hidden="true">
                <circle cx="110" cy="110" r="110" fill="#bbbbbb"></circle>
                <circle cx="110" cy="110" r="92" fill="none" stroke="#777777" stroke-width="12"></circle>
                <circle cx="110" cy="110" r="68" fill="none" stroke="#777777" stroke-width="12"></circle>
                <circle cx="110" cy="110" r="44" fill="none" stroke="#777777" stroke-width="12"></circle>
                <rect x="92" y="92" width="18" height="18" fill="#777777"></rect>
                <rect x="110" y="110" width="18" height="18" fill="#777777"></rect>
              </svg>
              <span class="city-name">Москва</span>
            </div>
          </a>
        </div>""")


def photograph(i, cls, sizes, backdrop=False):
    pic = PHOTOS[i]
    prefix = f"{assets}liquid/flower-{i}-"
    srcset = ", ".join(f"{prefix}{w}.webp {w}w" for w in pic["widths"])
    priority = 'fetchpriority="high"' if i == 0 else 'loading="lazy" decoding="async"'
    marked = ' data-glisse-backdrop' if backdrop else ''
    return (f'<img class="{cls}" src="{prefix}{pic["width"]}.webp" srcset="{srcset}" sizes="{sizes}" '
            f'width="{pic["width"]}" height="{pic["height"]}" alt="{esc(ALT[i])}" {priority}{marked}>')


def carousel(label, key, selection, start):
    cards = []
    for i, a in enumerate(selection, start):
        cards.append(f'<a href="{post(a)}" class="article-card is-visible"><div class="card-photo-wrap">'
                     + photograph(i, 'card-photo', '(max-width:700px) 270px, 380px')
                     + f'</div><h3 class="card-title">{esc(a["title"])}</h3>'
                     + f'<p class="card-excerpt">{esc(a["lead"])}</p></a>')
    actions = ''.join(f'<button hidden type="button" class="carousel-btn" data-step="{step}" '
                      f'aria-controls="rail-{key}" aria-label="{name}"> {icon} </button>'
                      for step, name, icon in [(-1, 'Предыдущая статья', '←'), (1, 'Следующая статья', '→')])
    archive_link = link('#articles', 'Все статьи', 'pill-btn pill-muted') if key == 'latest' else ''
    return (f'<section class="articles-section {key}-section" aria-label="{label}">'
            f'<div class="section-head"><h2 class="eyebrow">{label}</h2>{archive_link}</div>'
            f'<div class="carousel-viewport"><div class="carousel-track" id="rail-{key}">{"".join(cards)}</div>'
            f'<div class="carousel-controls">{actions}</div></div>'
            '<div class="progress-track" aria-hidden="true"><div class="progress-fill"></div></div></section>')


def front(stories, groups, total):
    hero = stories['tyulpany-v-vaze']
    topics_html = ''.join(link(topic_url(k), topics[k][0], 'dept-link is-visible') for k in groups)
    fresh = [stories[k] for k in ('vaza-po-buketu', 'buket-na-perviy-koncert', 'tyulpany-v-vaze', 'zelen-kak-cvet')]
    picks = [stories[k] for k in ('belyy-buket-polutona', 'dva-ottenka-rozovogo', 'buket-dlya-vysokoy-vazy', 'buket-privezli-domoy')]
    city_cards = CITIES.substitute({k: city_url(k) for k in cities})
    return f'''
    <div class="hero-wrap"><section class="hero" aria-label="Цветочный журнал">
      {photograph(0, 'hero-img', '100vw', True)}
      <div class="hero-glass surface"><div data-glass-material="regular" aria-hidden="true"></div>
        <p class="hero-kicker">{link(post(hero),hero['title'])} ↗</p>
        <h1 class="hero-title"><span class="line-mask"><span class="line-inner">Цветочный </span></span>
        <span class="line-mask"><span class="line-inner"><em>журнал</em></span></span></h1>
      </div></section></div>
    <div class="container">
      <nav class="dept-index" id="rubrics" aria-label="Рубрики журнала">{topics_html}</nav>
      {carousel('Материалы журнала','latest',fresh,1)}
      <section id="cities" class="cities-section"><h2 class="cities-heading">Наши города</h2>{city_cards}</section>
      {carousel('Выбор редакции','popular',picks,5)}
    </div>'''


def subscription():
    return f'''<section class="newsletter-band" aria-label="Подписка по RSS">
      {photograph(9, 'newsletter-bg', '100vw', True)}
      <div class="newsletter-glass surface"><div data-glass-material="regular" aria-hidden="true"></div>
      <h2 class="section-heading-serif">Журнал в вашей ленте</h2>
      <p class="newsletter-sub">Новые статьи по RSS</p>
      <div class="newsletter-form"><input class="newsletter-input" readonly value="{esc(origin+feed)}" aria-label="Адрес RSS">
      {link(base+'subscribe/','Подключить RSS','pill-btn pill-dark')}</div></div></section>'''
