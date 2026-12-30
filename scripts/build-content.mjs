import { readFile, writeFile, mkdir, readdir } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { marked } from 'marked';
import { execFileSync } from 'node:child_process';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const origin = 'https://schinchli.github.io';
const escape = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const read = name => readFile(path.join(root, name), 'utf8');
const write = async (name, content) => { await mkdir(path.dirname(path.join(root, name)), {recursive:true}); await writeFile(path.join(root, name), content); };
const homepage = await read('index.html');
const person = JSON.parse(homepage.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/)[1])['@graph'].find(item => item['@type'] === 'Person');

function frontmatter(source) {
  const match = source.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$/);
  if (!match) throw new Error('Content must begin with --- front matter');
  const meta = {};
  for (const line of match[1].split(/\r?\n/)) {
    const colon = line.indexOf(':');
    if (colon > 0) meta[line.slice(0, colon).trim()] = line.slice(colon + 1).trim().replace(/^(["'])(.*)\1$/, '$2');
  }
  for (const key of ['title','description','date']) if (!meta[key]) throw new Error(`Missing ${key}`);
  if (meta.description.length > 160) throw new Error(`Description over 160 characters: ${meta.title}`);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(meta.date)) throw new Error(`Invalid date: ${meta.date}`);
  return {meta, markdown:match[2]};
}

const nav = `<nav class="content-nav" aria-label="Primary"><div class="container"><a class="content-brand" href="/">Shashank Chinchli</a><div><a href="/about/">About</a><a href="/blog/">Blog</a><a href="/community/">Community</a><a href="/portfolio/">Full portfolio</a></div></div></nav>`;
function shell({title, description, url, schema, body, script='', image='/img/og.jpg'}) {
  const ogImage = image.startsWith('http') ? image : origin + image;
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${escape(title)}</title><meta name="description" content="${escape(description)}"><meta name="author" content="Shashank Chinchli"><meta name="robots" content="index, follow, max-image-preview:large"><meta name="referrer" content="strict-origin-when-cross-origin"><meta name="color-scheme" content="dark"><meta name="theme-color" content="#170c19"><link rel="canonical" href="${origin}${url}"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="alternate" type="application/rss+xml" title="Shashank Chinchli’s blog" href="/blog/feed.xml"><meta property="og:type" content="${schema['@type']==='BlogPosting'?'article':'website'}"><meta property="og:title" content="${escape(title)}"><meta property="og:description" content="${escape(description)}"><meta property="og:url" content="${origin}${url}"><meta property="og:image" content="${escape(ogImage)}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="${escape(title)}"><meta name="twitter:description" content="${escape(description)}"><meta name="twitter:image" content="${escape(ogImage)}"><link rel="stylesheet" href="/vendor/bootstrap.min.css"><link rel="stylesheet" href="/css/site.css?v=5d64859f"><link rel="stylesheet" href="/css/architect.css?v=20261129g"><link rel="stylesheet" href="/css/content.css?v=20261205b"><link rel="stylesheet" href="/css/hallmark.css?v=76bb2d6b"><script type="application/ld+json">${JSON.stringify(schema).replace(/</g,'\\u003c')}</script></head><body class="content-page"><a class="skip" href="#main">Skip to content</a>${nav}<main id="main">${body}</main><footer class="content-footer"><div class="container"><p>© 2026 Shashank Chinchli · Views are my own and not of my employer</p><a href="/">Architecture portfolio</a><a href="https://www.linkedin.com/in/shashankk/">LinkedIn</a><a href="https://www.youtube.com/@mr.cloudarchitect">YouTube</a><a href="https://www.instagram.com/mrcloudar/">Instagram</a><a href="/blog/feed.xml">RSS feed</a></div></footer>${script}</body></html>`;
}

const posts = [];
const generated = [];
for (const directory of ['posts','pages']) {
  for (const file of (await readdir(path.join(root,'content',directory))).filter(name=>name.endsWith('.md')).sort()) {
    const {meta, markdown} = frontmatter(await read(`content/${directory}/${file}`));
    if (meta.draft === 'true') continue;
    const slug = meta.slug || file.replace(/\.md$/,'');
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) throw new Error(`Invalid slug: ${slug}`);
    const url = directory === 'posts' ? `/blog/${slug}/` : `/${slug}/`;
    if (directory === 'pages' && ['blog','portfolio','aws-community','community','writing'].includes(slug)) throw new Error(`Reserved slug: ${slug}`);
    const schema = directory === 'posts' ? {'@context':'https://schema.org','@type':'BlogPosting',headline:meta.title,description:meta.description,datePublished:meta.date,dateModified:meta.date,author:person,mainEntityOfPage:origin+url,image:meta.image?(meta.image.startsWith('http')?meta.image:origin+meta.image):origin+'/img/og.jpg',inLanguage:'en'} : meta.repo ? {'@context':'https://schema.org','@type':'WebPage',name:meta.title,description:meta.description,dateModified:meta.date,url:origin+url,author:person,mainEntity:{'@type':'SoftwareSourceCode',name:meta.title.split(' — ')[0],description:meta.description,codeRepository:meta.repo,author:person}} : {'@context':'https://schema.org','@type':'ProfilePage',name:meta.title,description:meta.description,dateModified:meta.date,url:origin+url,mainEntity:person};
    const html = marked.parse(markdown);
    const body = `<header class="content-hero"><div class="container content-width"><p class="eyebrow">${directory==='posts'?escape(meta.category||'Architecture note'):'Senior Solutions Architect'}</p><h1>${escape(meta.title)}</h1><p class="post-meta">Shashank Chinchli${directory==='posts'?` · <time datetime="${meta.date}">${meta.date}</time>`:' · Bengaluru, India'}</p></div></header><div class="container content-width"><article class="article-body">${html}</article><p class="content-back"><a href="${directory==='posts'?'/blog/':'/'}">${directory==='posts'?'All blog posts':'Architecture portfolio'}</a></p></div>`;
    await write(`${url.slice(1)}index.html`, shell({title:meta.title.includes('Shashank Chinchli')?meta.title:meta.title+' | Shashank Chinchli',description:meta.description,url,schema,body,image:meta.image||'/img/og.jpg'}));
    generated.push({url,date:meta.date});
    if (directory === 'posts') posts.push({...meta,url,publication:'On this website'});
  }
}
posts.push({title:'Enforce calendar rules in code when building an AI agent',description:'Typed tools, conflict checks, tradeoffs and validation with Strands Agents, Amazon Bedrock and SQLite.',date:'2026-10-31',category:'Architecture',publication:'On this website',url:'/writing/reliable-ai-tools/',image:'https://opengraph.githubassets.com/1/schinchli/strands-calendar-agent',imageAlt:'GitHub preview of the strands-calendar-agent repository that accompanies the article'});
const external = JSON.parse(await read('content/external-posts.json'));
const allPosts = [...posts,...external].sort((a,b)=>b.date.localeCompare(a.date));
const categories = [...new Set(allPosts.map(p=>p.category))].sort();
const slug = value => String(value).toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'').slice(0,60);
const months = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
const niceDate = d => { const [y,m,day] = d.split('-'); return [day && Number(day), m && months[Number(m)-1], y].filter(Boolean).join(' '); };
// Image-first cards: hero image on the left, generated cover (scripts/build-home.py) as fallback.
const cards = allPosts.map((post, index) => {
  const cover = `/img/covers/${slug(post.title)}.svg`;
  const image = post.image || cover;
  const alt = post.image ? (post.imageAlt || `Hero image for ${post.title}`) : `Cover artwork for ${post.title}`;
  return `<article class="blog-entry" data-category="${escape(post.category)}"><a class="blog-media" href="${escape(post.url)}" tabindex="-1" aria-hidden="true"><img src="${escape(image)}" data-fallback="${escape(cover)}" alt="${escape(alt)}" width="480" height="270" loading="${index ? 'lazy' : 'eager'}" decoding="async" referrerpolicy="no-referrer"></a><div class="blog-body"><p class="post-meta"><time datetime="${post.date}">${niceDate(post.date)}</time> · ${escape(post.publication)}</p><h2><a href="${escape(post.url)}">${escape(post.title)}</a></h2>${post.description?`<p>${escape(post.description)}</p>`:''}<span class="post-category">${escape(post.category)}</span></div></article>`;
}).join('');
await write('blog/index.html',shell({title:'Architecture Blog | Shashank Chinchli',description:'Architecture notes, AWS and generative AI guides, cloud security articles and community learning by Shashank Chinchli, Senior Solutions Architect.',url:'/blog/',schema:{'@context':'https://schema.org','@type':'Blog',name:'Shashank Chinchli’s architecture blog',url:origin+'/blog/',author:person},body:`<header class="content-hero"><div class="container content-width"><p class="eyebrow">Architecture, engineering &amp; community</p><h1>Notes from the work.</h1><p class="intro">Architectural decisions, practical implementations, and lessons shared with builders. Original posts and links to my published articles, newest first.</p></div></header><div class="container content-width"><div class="content-controls"><div><label for="blog-search">Search articles</label><input type="search" id="blog-search" placeholder="Topic or keyword"></div><div><label for="blog-category">Topic</label><select id="blog-category"><option value="">All topics</option>${categories.map(c=>`<option value="${escape(c)}">${escape(c)}</option>`).join('')}</select></div></div><p id="blog-count" class="post-meta" role="status">${allPosts.length} articles</p><div class="blog-list">${cards}</div><p class="content-back"><a href="/blog/feed.xml">Subscribe with RSS</a></p></div>`,script:'<script src="/js/blog.js?v=20261205" defer></script>'}));
const items = posts.sort((a,b)=>b.date.localeCompare(a.date)).map(p=>`<item><title>${escape(p.title)}</title><link>${origin}${p.url}</link><guid>${origin}${p.url}</guid><pubDate>${new Date(p.date+'T00:00:00+05:30').toUTCString()}</pubDate><description>${escape(p.description)}</description></item>`).join('');
await write('blog/feed.xml',`<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Shashank Chinchli’s architecture blog</title><link>${origin}/blog/</link><description>Architecture, engineering and community notes.</description>${items}</channel></rss>`);
let sitemap = await read('sitemap.xml');
for (const {url} of [...generated,{url:'/blog/'}]) {
  const escapedURL = (origin+url).replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
  sitemap = sitemap.replace(new RegExp(`\\s*<url><loc>${escapedURL}</loc>[\\s\\S]*?</url>`,'g'),'');
}
sitemap = sitemap.replace('</urlset>',[...generated,{url:'/blog/',date:[...allPosts.map(p=>p.date),'2026-11-29'].sort().at(-1)}].map(p=>`  <url><loc>${origin}${p.url}</loc><lastmod>${p.date}</lastmod></url>`).join('\n')+'\n</urlset>');
await write('sitemap.xml',sitemap);
console.log(`Built ${posts.length-1} Markdown blog post, ${generated.length-(posts.length-1)} custom page, an ${allPosts.length}-article blog index, RSS and sitemap entries.`);

execFileSync('python3', [path.join(root, 'scripts/source_links.py')], {stdio:'inherit'});
