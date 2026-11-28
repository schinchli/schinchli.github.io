const hostFilter = document.getElementById('host-filter');
const years = Array.from(document.querySelectorAll('.year-archive'));

function filterContributions(expandMatches) {
  let total = 0;
  years.forEach(year => {
    let count = 0;
    year.querySelectorAll('.host-group').forEach(group => {
      const matches = !hostFilter.value || group.dataset.host === hostFilter.value;
      group.hidden = !matches;
      if (matches) count += group.querySelectorAll('.timeline-entry').length;
    });
    year.hidden = count === 0;
    year.querySelector('.year-count').textContent = `${count} ${count === 1 ? 'contribution' : 'contributions'}`;
    if (expandMatches && count) year.open = true;
    total += count;
  });
  document.getElementById('archive-count').textContent = `${total} ${total === 1 ? 'contribution' : 'contributions'}${hostFilter.value ? ' · ' + hostFilter.value : ' · all communities and sources'}`;
}

function openContributionYear() {
  const target = document.getElementById(location.hash.slice(1));
  if (target && target.matches('.year-archive')) {
    if (target.hidden) {
      hostFilter.value = '';
      filterContributions(false);
    }
    target.open = true;
  }
}

hostFilter.addEventListener('change', () => filterContributions(true));
openContributionYear();
addEventListener('hashchange', openContributionYear);
