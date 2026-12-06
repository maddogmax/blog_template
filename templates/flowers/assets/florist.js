const finder = document.querySelector('[data-search]');
if (finder) {
  const input = finder.querySelector('input');
  const topic = finder.querySelector('#filter-topic');
  const kind = finder.querySelector('#filter-kind');
  const city = finder.querySelector('#filter-city');
  const items = Array.from(document.querySelectorAll('.hit'));
  const normalize = value => value.toLocaleLowerCase('ru').replaceAll('ё','е');
  function filter() {
    const terms = normalize(input.value.trim()).split(/\s+/).filter(Boolean);
    let count = 0;
    for (const item of items) {
      const visible = (!topic.value || item.dataset.topic===topic.value)
        && (!kind.value || item.dataset.kind===kind.value)
        && (!city.value || item.dataset.city===city.value)
        && terms.every(t => normalize(item.dataset.searchText).includes(t));
      item.hidden = !visible;
      if (visible) count++;
    }
    document.querySelector('#search-count').textContent = count ? 'Найдено материалов: ' + count : 'Совпадений нет. Попробуйте название цветка или город.';
  }
  input.addEventListener('input',filter);
  topic.addEventListener('change',filter);
  kind.addEventListener('change',filter);
  city.addEventListener('change',filter);
  finder.querySelector('#clear-search').addEventListener('click',()=>{
    input.value='';topic.value='';city.value='';kind.value='';filter();input.focus();
  });
  filter();
}
const brief = document.querySelector('[data-brief]');
if (brief) {
  const params = new URLSearchParams(location.search);
  const city = params.get('city');
  const option = Array.from(brief.elements.city.options).find(o => o.dataset.code === city);
  if (option) option.selected=true;
  const flower = Array.from(brief.elements.bouquet.options).find(o => o.dataset.flower === params.get('flower'));
  if (flower) flower.selected=true;
  const tones = params.get('tones');
  if (tones) brief.elements.note.value=('Палитра: '+tones).slice(0,500);
  brief.querySelector('button').hidden=false;
  brief.addEventListener('submit', event => {
    event.preventDefault();
    const data=new FormData(brief);
    const text=['Пожелания к букету','Город: '+data.get('city'),'Композиция: '+data.get('bouquet'),'Детали: '+(data.get('note').trim()||'уточнить при заказе')].join('\n');
    const url=URL.createObjectURL(new Blob(['\uFEFF'+text+'\n'],{type:'text/plain;charset=utf-8'}));
    const a=document.createElement('a');a.href=url;a.download='pozhelaniya-k-buketu.txt';a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
    brief.querySelector('output').textContent='Файл с пожеланиями подготовлен.';
  });
}
