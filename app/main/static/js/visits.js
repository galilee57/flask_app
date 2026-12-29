(() => {
  const root = document.documentElement;
  const theme = document.querySelector('#theme');
  const syncTheme = () => theme.setAttribute('aria-pressed', String(root.classList.contains('night')));
  syncTheme();
  theme.onclick = () => {
    const dark = root.classList.toggle('night');
    syncTheme();
    try { localStorage.setItem('portfolio-theme', dark ? 'dark' : 'light'); } catch {}
  };

  const lang = document.querySelector('#visit-lang');
  lang.onclick = () => {
    const target = new URL(lang.href);
    const url = new URL(location.href);
    url.searchParams.set('lang', target.searchParams.get('lang'));
    lang.href = url.href;
  };

  const hero = document.querySelector('.visit-hero');
  if (hero && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const shift = () => hero.style.setProperty('--shift', Math.min(scrollY * .23, 128) / 16 + 'rem');
    shift();
    addEventListener('scroll', shift, {passive: true});
  }

  const modal = document.getElementById('resume');
  const tabs = [...modal.querySelectorAll('[role=tab]')];
  function select(index) {
    tabs.forEach((tab, i) => {
      tab.setAttribute('aria-selected', String(i === index));
      tab.tabIndex = i === index ? 0 : -1;
      document.getElementById(tab.getAttribute('aria-controls')).hidden = i !== index;
    });
    tabs[index].focus();
  }
  document.getElementById('openCV').onclick = () => {
    modal.showModal();
    select(0);
  };
  tabs.forEach((tab, i) => {
    tab.onclick = () => select(i);
    tab.onkeydown = event => {
      const n = tabs.length;
      const next = {ArrowRight: (i+1)%n, ArrowLeft: (i+n-1)%n, Home: 0, End: n-1}[event.key];
      if (Number.isInteger(next)) {
        event.preventDefault();
        select(next);
      }
    };
  });
  modal.onclick = event => {
    if (event.target !== modal) return;
    const rect = modal.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) modal.close();
  };

  const field = document.getElementById('entry-search');
  if (!field) return;
  const url = new URL(location.href);
  const buttons = [...document.querySelectorAll('[data-filter]')];
  const normal = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
  const cards = [...document.querySelectorAll('[data-keywords]')].map(el => ({
    el, text: normal(el.textContent + ' ' + el.dataset.keywords)
  }));
  function filter(kind) {
    if (!buttons.some(b => b.dataset.filter === kind)) kind = 'all';
    const words = normal(field.value).split(/\s+/);
    let count = 0;
    for (const {el, text} of cards) {
      el.hidden = !([el.dataset.kind, el.dataset.origin, 'all'].includes(kind) &&
                    words.every(word => text.includes(word)));
      if (!el.hidden) count++;
    }
    buttons.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.filter === kind)));
    document.getElementById('entry-count').textContent = count;
    document.getElementById('no-entries').hidden = count > 0;
    if (kind === 'all') url.searchParams.delete('filter');
    else url.searchParams.set('filter', kind);
    if (field.value) url.searchParams.set('q', field.value);
    else url.searchParams.delete('q');
    history.replaceState(null, '', url);
  }
  const refresh = () => filter(url.searchParams.get('filter'));
  buttons.forEach(b => b.onclick = () => filter(b.dataset.filter));
  field.oninput = refresh;
  document.getElementById('entry-reset').onclick = () => {
    field.value = '';
    filter('all');
    field.focus();
  };
  refresh();
})();
