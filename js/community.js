const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
const panels = Array.from(document.querySelectorAll('.archive-panel'));

function filterPanel(panel, expandMatches = false) {
  const filter = panel.querySelector('[data-host-filter]');
  let total = 0;
  panel.querySelectorAll('.year-archive').forEach(year => {
    let count = 0;
    year.querySelectorAll('.host-group').forEach(group => {
      group.hidden = Boolean(filter.value && group.dataset.host !== filter.value);
      if (!group.hidden) count += group.querySelectorAll('.timeline-entry').length;
    });
    year.hidden = count === 0;
    year.querySelector('.year-count').textContent = `${count} ${count === 1 ? 'record' : 'records'}`;
    if (expandMatches && count) year.open = true;
    total += count;
  });
  panel.querySelector('.archive-count').textContent = `${total} ${total === 1 ? 'record' : 'records'} · ${filter.value || 'all communities and sources'}`;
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
  const panel = target.closest('.archive-panel');
  if (!panel) return;
  activatePanel(panel.id);
  if (target.matches('.year-archive')) {
    if (target.hidden) {
      panel.querySelector('[data-host-filter]').value = '';
      filterPanel(panel);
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
panels.forEach(panel => panel.querySelector('[data-host-filter]').addEventListener('change', () => filterPanel(panel, true)));
openHash();
addEventListener('hashchange', openHash);
