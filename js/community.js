const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
const panels = Array.from(document.querySelectorAll('.archive-panel'));

const scopeButtons = Array.from(document.querySelectorAll('[data-scope]'));
let awsOnly = new URLSearchParams(location.search).get('view') === 'aws';
const inScope = entry => !awsOnly || entry.dataset.ecosystems.split(' ').includes('aws');

function filterPanel(panel, expandMatches = false) {
  const host = panel.querySelector('[data-host-filter]').value;
  const yearFilter = panel.querySelector('[data-year-filter]').value;
  const query = panel.querySelector('[data-archive-search]').value.trim().toLocaleLowerCase();
  const terms = query.split(/\s+/).filter(Boolean);
  let total = 0;
  panel.querySelectorAll('.year-archive').forEach(year => {
    let count = 0;
    year.querySelectorAll('.host-group').forEach(group => {
      let groupCount = 0;
      group.querySelectorAll('.timeline-entry').forEach(entry => {
        const text = entry.textContent.toLocaleLowerCase();
        const matches = inScope(entry)
          && (!host || group.dataset.host === host)
          && (!yearFilter || year.dataset.year === yearFilter)
          && terms.every(term => text.includes(term));
        entry.hidden = !matches;
        if (matches) groupCount++;
      });
      group.hidden = groupCount === 0;
      count += groupCount;
    });
    year.hidden = count === 0;
    year.querySelector('.year-count').textContent = `${count} ${count === 1 ? 'record' : 'records'}`;
    if (expandMatches && count) year.open = true;
    total += count;
  });
  panel.querySelector('.archive-count').textContent = `${total} ${total === 1 ? 'contribution' : 'contributions'}${awsOnly ? ' · AWS only' : ''}${host ? ` · ${host}` : ''}${yearFilter ? ` · ${yearFilter}` : ''}`;
  panel.querySelector('.archive-empty').hidden = total !== 0;
}

function clearFilters(panel) {
  panel.querySelectorAll('[data-host-filter], [data-year-filter], [data-archive-search]').forEach(input => { input.value = ''; });
  filterPanel(panel, true);
}

function applyScope() {
  scopeButtons.forEach(button => button.setAttribute('aria-pressed', String((button.dataset.scope === 'aws') === awsOnly)));
  panels.forEach(panel => {
    filterPanel(panel);
    document.querySelector(`#${panel.getAttribute('aria-labelledby')} span`).textContent = Array.from(panel.querySelectorAll('.timeline-entry')).filter(inScope).length;
  });
}

function activatePanel(id, focusTab = false) {
  const selected = panels.find(panel => panel.id === id);
  if (!selected) return;
  panels.forEach(panel => { panel.hidden = panel !== selected; });
  tabs.forEach(tab => {
    const active = tab.getAttribute('aria-controls') === id;
    tab.setAttribute('aria-selected', String(active));
    tab.tabIndex = active ? 0 : -1;
    if (active && focusTab) tab.focus();
  });
}

function openHash() {
  const target = document.getElementById(location.hash.slice(1));
  if (!location.hash) { activatePanel('speaking-history'); return; }
  if (!target) return;
  if (target.id === 'metrics') {
    target.open = true;
    target.scrollIntoView({block: 'start'});
    return;
  }
  const panel = target.closest('.archive-panel');
  if (!panel) return;
  activatePanel(panel.id);
  if (target.matches('.year-archive')) {
    if (target.hidden) {
      clearFilters(panel);
    }
    target.open = true;
  }
  // The browser cannot initially scroll to a hidden code/resources target.
  target.scrollIntoView({block: 'start'});
}

tabs.forEach((tab, index) => {
  tab.addEventListener('click', event => {
    event.preventDefault();
    const id = tab.getAttribute('aria-controls');
    activatePanel(id);
    history.pushState(null, '', `#${id}`);
  });
  tab.addEventListener('keydown', event => {
    let next;
    if (event.key === 'ArrowRight') next = (index + 1) % tabs.length;
    if (event.key === 'ArrowLeft') next = (index + tabs.length - 1) % tabs.length;
    if (event.key === 'Home') next = 0;
    if (event.key === 'End') next = tabs.length - 1;
    if (next === undefined) return;
    event.preventDefault();
    const id = tabs[next].getAttribute('aria-controls');
    activatePanel(id, true);
    history.replaceState(null, '', `#${id}`);
  });
});
panels.forEach(panel => {
  panel.querySelectorAll('[data-host-filter], [data-year-filter]').forEach(input => input.addEventListener('change', () => filterPanel(panel, true)));
  panel.querySelector('[data-archive-search]').addEventListener('input', () => filterPanel(panel, true));
  panel.querySelector('[data-reset-filters]').addEventListener('click', () => clearFilters(panel));
});
scopeButtons.forEach(button => button.addEventListener('click', () => {
  awsOnly = button.dataset.scope === 'aws';
  const url = new URL(location.href);
  if (awsOnly) url.searchParams.set('view', 'aws');
  else url.searchParams.delete('view');
  history.replaceState(null, '', url);
  applyScope();
}));
if (awsOnly) applyScope();
openHash();
addEventListener('hashchange', openHash);
