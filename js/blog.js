const search = document.getElementById('blog-search');
const category = document.getElementById('blog-category');
const posts = [...document.querySelectorAll('.blog-entry')];
function filterPosts() {
  const query = search.value.trim().toLocaleLowerCase();
  let count = 0;
  for (const post of posts) {
    const visible = (!category.value || post.dataset.category === category.value) && (!query || post.textContent.toLocaleLowerCase().includes(query));
    post.hidden = !visible;
    if (visible) count++;
  }
  document.getElementById('blog-count').textContent = `${count} ${count === 1 ? 'article' : 'articles'}`;
}
search.addEventListener('input', filterPosts);
category.addEventListener('change', filterPosts);
