# Portfolio rules

This site is the public portfolio of a **Senior Solutions Architect**. Every page, card, data file and build script follows these rules. Shashank set the principle on 12 December 2026: "everything has to be verified, structured accordingly and drafted per seniority level". The rest of this file applies it, together with the standing rules he gave earlier.

Read this before changing any content. `CONTENT.md` explains how to add content; this file explains what may be published.

## 1. Verify before publishing

- Check every claim, title, role, date, number and link at its **primary source** before it goes live: Credly for certifications, the GitHub or GitLab API for code, the organiser's event page or post for talks, the publisher's page for articles, YouTube for videos.
- Record when a record was checked in its `reviewed` field (ISO date).
- Keep unknown parts unknown. A year is better than an invented day; "Not recorded" is better than an estimated duration.
- Remove or reword anything a source does not support. Do not soften it into a vaguer claim that still implies the same thing.
- Derive counts from the data (`scripts/public_metrics.py`); never type a total by hand.
- Output counts (sessions, articles, pull requests) are outputs. Do not present them as audience size, customer adoption or business impact.
- Reference implementations are not production deployments. Say "reference implementation" unless a public source shows production use.
- Self-reported facts that have no public source (for example years of experience) stay in Shashank's own words and are listed as self-reported in the audit report.
- Re-check anything that changes over time at every release: pull-request state, upcoming versus past events, certification validity, employer and title.
- A link that fails or redirects to an unrelated page is fixed or removed before release.

## 2. Contributions

- **Code:** list only merged pull requests and merge requests. Open, draft and closed-unmerged pull requests and issues are not listed. Any link to a GitHub search of his pull requests filters on `is:merged`.
- **Speaking and organising:** a role (speaker, co-host, organiser, emcee) appears only when the event's own page or the organiser's post credits him with it. Being pictured or tagged is not a role.
- **Upcoming events** are labelled upcoming and move to past only after the date has passed.
- **Photos** are credited to their source; generated artwork is labelled as such.

## 3. Senior-level structure and writing

- **Lead with scope and ownership.** Each role and case study starts with what he owned: the customers or segment, the region, the decisions, the teams he led or enabled. Activity lists come after.
- **First screen proves the level:** title, employer, specialism, region and two or three verified proof points (for example AWS Golden Jacket, AWS Community Builder, AWS Summit speaker).
- **Order sections by hiring relevance:** role and scope, experience, architecture case studies, thought leadership (talks, writing), community leadership, credentials, learning content.
- **Case studies** cover problem, constraints, architecture decisions, trade-offs, validation and next step, with the result only as far as a source supports it.
- **Voice:** first person on personal pages, active verbs, plain specific nouns (services, industries, regions). Senior verbs where the source supports them: led, designed, advised, owned, established, enabled.
- **Avoid:** hype ("passionate", "guru", "rockstar", "world-class"), exclamation marks, junior framing about himself ("beginner", "learning to", "trying"), vague filler ("various", "many things"), and unverified superlatives ("first", "only", "best").
- **Keep it scannable:** one idea per paragraph, short card summaries, the detail under "Know more".

## 4. Standing rules

- Every link to another page opens in a new tab with `rel="noopener noreferrer"`. In-page `#` anchors and `mailto:` links do not.
- The footer reads exactly: **Views are my own and not of my employer**.
- No em dashes in visible copy. Say "14 AWS certifications earned", never "14x AWS Certified": two of them have since expired.
- No résumé or CV download anywhere on the site.
- The homepage hero shows all **14** AWS certification badges from Credly, including the expired Solutions Architect ones.
- No open-to-work, job-seeking or availability wording unless Shashank asks for it.
- `/aws-community-builder/` stays unlisted (`noindex`, not in navigation or the sitemap) until Shashank decides otherwise.

## 5. Release checklist

1. Run the builders: `python3 scripts/render-community.py`, `python3 scripts/render-contribution-log.py`, `python3 scripts/build-home.py`, `python3 scripts/source_links.py` (and `node scripts/build-content.mjs` when Markdown changed).
2. Search the output for unmerged pull requests, "open", "in review", "draft" and "not merged" next to code entries.
3. Confirm the footer text, 14 hero badges, new-tab links and no résumé link.
4. Push to `main`, wait for the Pages deployment, and check the changed pages live at desktop and mobile widths.
5. Note in the commit message what was verified and what could not be.
