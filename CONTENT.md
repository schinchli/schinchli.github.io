# Add a blog post or custom page

The site publishes static HTML on GitHub Pages. Codex can create, review, build and publish content from this repository. There is no separate web admin or paid CMS.

## Blog posts

Add `content/posts/my-topic.md`:

```markdown
---
title: A clear article title
description: A specific summary of at most 160 characters.
date: 2026-11-28
category: Architecture
---

Write the article here. Use Markdown headings, lists, links and code blocks.
```

It publishes at `/blog/my-topic/`. Set `draft: true` in the front matter to keep a new post out of the build. To withdraw an already published post, also remove its generated HTML and sitemap entry as part of the change.

## Custom pages

Add the same front matter to `content/pages/my-page.md`, with `slug: my-page`. The generated page appears at `/my-page/`. Do not reuse `blog`, `portfolio`, `aws-community`, `community` or `writing`, which are existing sections.

## Build and publish

```sh
npm ci
npm run build
```

`npm run build` runs the community, content, homepage and link builders in that order.

Review the generated HTML, links, dates and mobile layout before committing. Commit the Markdown source and generated files, then merge into `main`; the existing GitHub Pages deployment publishes the result. The generator updates the blog index, RSS and sitemap.

Example request to Codex: “Add a blog post about [topic] using these notes, preview it, and publish it to my portfolio.” For a custom page: “Create a page at /[slug]/ from this content, link it from [destination], and publish it.”

## AWS contributions

Edit `data/aws-contributions.json`. Each record needs a date, host/community, category, role, short context, and source links. Keep an unknown month/day unknown: `2025` is preferable to an invented full date.

```sh
python3 scripts/render-community.py
```

The archive is grouped by year, community/source, and descending date within each group. Update pull-request statuses only after checking their source.


The AWS contribution archive has four separate tabs. Set each record's `tab` to `speaking`, `leadership`, `code`, or `resources` in `data/aws-contributions.json`. Speaking is the default view. Keep SDK pull requests in `code`; articles, independent tutorials and learning programs belong in `resources`; Indore event organizing belongs in `leadership`. Public event recordings remain with their speaking sessions.

Use `mentions` for sourced organizer posts, attendee recaps and public comments, with `kind`, `author`, `body` (a short factual paraphrase), and `url`. Keep these distinct from co-presenter credits. Store credited event assets in `photos`; do not infer a speaking role from being tagged or pictured. Run `npm run build:community` after data changes. The homepage’s open-source card links directly to `#code`.

Indore leadership has its own sourced group photograph and organizing-team announcement in `indoreLeadership`. Keep scheduled events distinct from completed ones and confirm presenter credits independently. Do not infer attendance from RSVP counts or a ceremonial role from a group photograph.

Every link to a page opens in a new tab; in-page `#` anchors and `mailto:` links do not. Images in the contribution archive open their credited original source. Card images on the homepage (`.hc-media`) and blog index (`.blog-media`) open the same page as the card title. Portraits link to the public LinkedIn profile. `scripts/source_links.py` applies this to all HTML pages; the content builders retain it. Run `npm run build:links` after editing static HTML directly. Preserve `noopener noreferrer` on links that open a new tab.

Contribution entries use one short when/where/how overview, with longer facts and concepts under Know more. Add `time` only when a source documents it, including the time zone. Each tab has independent topic search, community and year filters.

Speaking and Indore leadership use Bootstrap event cards. Keep a short, source-grounded `intro` and a `readerLink` with a useful label. The first credited photograph appears on the left; additional photographs, full metadata and concepts stay under Know more. Entries without verified photos use the full text column. Do not imply a recording exists when linking to an event page.

The community generator builds two static archives: `/aws-community/` includes only records with `aws` in `ecosystems`; `/community/` includes every documented DevRel contribution. Explicit tagging keeps third-party hosts with AWS-focused sessions in the AWS view while excluding unrelated talks. Every event needs a `thumbnail` with a source, alt text, caption and kind. Prefer credited event photos, official event artwork and recording thumbnails; generated session overview artwork must be labeled as such.

## Public output metrics and architecture case studies

`scripts/public_metrics.py` derives homepage and archive totals from the contribution records. Run both content builders after changes. Session records are not unique-event or attendance totals; presenting and organizing can overlap. Article counts refer to the source-linked contribution archive, not the complete blog index. Keep planned sessions distinct from past sessions. Verify merged PRs through GitHub before updating their status; `data/contribution-verification.json` stores the dated review snapshot. Counts are outputs, not customer adoption or business-impact claims.

Project case studies live in `content/pages/aws-sow-validator.md` and `content/pages/calendar-agent.md`. Explain the problem, architecture decisions, trade-offs, validation and next step. Attribute repository-reported results; do not describe reference implementations as production deployments without supporting material. Avoid precise current certification counts unless the credential record has been checked.

## Homepage

`scripts/build-home.py` (`npm run build:home`) generates `index.html` from `data/home.json` (profile, social links, experience, credentials, projects, YouTube videos and playlists, GitLab merge requests), `data/aws-contributions.json` (talks, community and GitHub contributions), `content/external-posts.json` and the blog front matter. Do not edit `index.html` by hand.

Every contribution renders as an image-first card: hero image on the left, then date and source, title, summary and a link. Set `image` and `imageAlt` on an external post or in a Markdown post's front matter to use its real hero image; otherwise the builder writes a cover to `img/covers/` and uses it as the image and as the fallback when a remote image fails to load. The builder also writes the homepage JSON-LD (`Person` with `sameAs`, article and video lists), the Content-Security-Policy image hosts and the homepage sitemap entry. Add a new image host only from a source that publishes the image itself.
