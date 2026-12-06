// Homepage behaviour: image fallbacks, "show all" per section, topic and text filters.
(() => {
  'use strict';

  // Swap a broken remote image for the generated cover, once.
  document.querySelectorAll('img[data-fallback]').forEach((img) => {
    const swap = () => {
      if (img.dataset.swapped) return;
      img.dataset.swapped = '1';
      img.src = img.dataset.fallback;
    };
    img.addEventListener('error', swap);
    if (img.complete && img.naturalWidth === 0 && img.currentSrc) swap();
  });

  // Video tabs: long videos first, Shorts second.
  const vtabs = [...document.querySelectorAll('.vtabs [role=tab]')];
  const selectTab = (tab, focus) => {
    vtabs.forEach((t) => {
      const on = t === tab;
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
    });
    if (focus) tab.focus();
  };
  vtabs.forEach((tab, i) => {
    tab.addEventListener('click', () => selectTab(tab));
    tab.addEventListener('keydown', (ev) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[ev.key];
      if (step) { ev.preventDefault(); selectTab(vtabs[(i + step + vtabs.length) % vtabs.length], true); }
    });
  });

  const grids = [...document.querySelectorAll('.hc-grid')];
  const expanded = new WeakSet();

  const applyLimits = (filtering) => {
    grids.forEach((grid) => {
      const cards = [...grid.querySelectorAll('.hc')];
      const limit = Number(grid.dataset.limit) || cards.length;
      const button = grid.parentElement.querySelector('.show-more');
      const visible = cards.filter((c) => !c.classList.contains('is-filtered'));
      const capped = !filtering && !expanded.has(grid);
      visible.forEach((c, i) => c.classList.toggle('is-hidden', capped && i >= limit));
      cards.filter((c) => c.classList.contains('is-filtered')).forEach((c) => c.classList.remove('is-hidden'));
      if (button) {
        const hiddenCount = capped ? Math.max(0, visible.length - limit) : 0;
        button.hidden = hiddenCount === 0;
        button.textContent = `Show all ${visible.length}`;
      }
      const empty = grid.parentElement.querySelector('.empty');
      if (empty) empty.hidden = visible.length > 0;
    });
  };

  grids.forEach((grid) => {
    const button = grid.parentElement.querySelector('.show-more');
    if (!button) return;
    button.addEventListener('click', () => {
      expanded.add(grid);
      const firstHidden = grid.querySelector('.hc.is-hidden a[href]');
      applyLimits(false);
      if (firstHidden) firstHidden.focus({ preventScroll: true });
    });
  });

  // Views: show only the sections a visitor cares about, in a fitting order. Shareable as ?view=.
  const main = document.getElementById('main');
  const views = [...document.querySelectorAll('.view')];
  const secs = [...main.querySelectorAll(':scope > section.sec')];
  const setView = (btn, push) => {
    const ids = btn.dataset.view === 'all' ? null : btn.dataset.view.split(' ');
    secs.forEach((sec) => {
      const at = ids ? ids.indexOf(sec.id) : -1;
      sec.hidden = Boolean(ids) && at < 0;
      sec.style.order = ids && at >= 0 ? at : '';
    });
    views.forEach((v) => { v.classList.toggle('is-on', v === btn); v.setAttribute('aria-pressed', String(v === btn)); });
    if (push) {
      const u = new URL(location.href);
      if (ids) u.searchParams.set('view', views.indexOf(btn)); else u.searchParams.delete('view');
      history.replaceState(null, '', u);
    }
  };
  const showAll = () => setView(views[0], true);
  views.forEach((v) => v.addEventListener('click', () => setView(v, true)));
  const start = views[Number(new URLSearchParams(location.search).get('view'))];
  if (start) setView(start, false);
  // A jump link or a search must never land on a hidden section.
  document.addEventListener('click', (ev) => {
    const a = ev.target.closest('a[href^="#"]');
    const t = a && document.getElementById(a.getAttribute('href').slice(1));
    if (t && t.closest('section[hidden]')) showAll();
  });

  const input = document.getElementById('q');
  const chips = [...document.querySelectorAll('.chip')];
  const status = document.getElementById('filter-status');
  let topic = '';

  const run = () => {
    const words = (input ? input.value : '').toLowerCase().trim().split(/\s+/).filter(Boolean);
    const filtering = Boolean(topic || words.length);
    if (filtering) showAll();
    let shown = 0;
    document.querySelectorAll('.hc').forEach((card) => {
      const topics = (card.dataset.topics || '').split(' ');
      const text = card.dataset.search || card.textContent.toLowerCase();
      const ok = (!topic || topics.includes(topic)) && words.every((w) => text.includes(w));
      card.classList.toggle('is-filtered', !ok);
      if (ok) shown += 1;
    });
    applyLimits(filtering);
    if (status) {
      status.textContent = filtering
        ? `${shown} ${shown === 1 ? 'item matches' : 'items match'}${topic ? ` the ${chips.find((c) => c.dataset.topic === topic).textContent} topic` : ''}${words.length ? ` “${input.value.trim()}”` : ''}.`
        : '';
    }
  };

  chips.forEach((chip) => chip.addEventListener('click', () => {
    topic = chip.dataset.topic;
    chips.forEach((c) => {
      c.classList.toggle('is-on', c === chip);
      c.setAttribute('aria-pressed', String(c === chip));
    });
    run();
  }));
  chips.forEach((c) => c.setAttribute('aria-pressed', String(c.classList.contains('is-on'))));
  if (input) input.addEventListener('input', run);

  applyLimits(false);
})();
