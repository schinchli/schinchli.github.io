document.getElementById('nav').addEventListener('click', function (event) {
  const link = event.target.closest('a');
  if (link && link.getAttribute('href').startsWith('#')) {
    const nav = document.getElementById('nav');
    if (nav.classList.contains('show')) bootstrap.Collapse.getOrCreateInstance(nav).hide();
  }
});
