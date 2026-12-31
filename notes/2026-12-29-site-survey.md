# dpsnc.net site survey — 2026-12-29

Quick, low-volume look at how dpsnc.net responds to automated readers, to guide question
design. No pages were read beyond the homepage, robots.txt, and sitemap.

## Findings

1. **Bot challenge on pages.** A plain HTTP request to `https://www.dpsnc.net/` (with a normal
   browser User-Agent) returns HTTP 200 with a ~3 KB page titled **"Client Challenge"** that
   says "JavaScript is disabled in your browser. Please enable JavaScript to proceed." Assets
   load from `/_fs-ch-…/`. An AI web-fetch tool got only the title "DURHAM PUBLIC SCHOOLS |
   Home" and no content.
   - Likely effect: AI assistants' fetch tools, and other non-JavaScript clients, can't read
     DPS pages directly. They have to rely on search engine indexes or caches.
   - Search engines may be allowlisted. Unknown; check in the evaluation.
   - **We will not bypass this.** Ground truth is checked by a person in a normal browser.
   - Relevant AFDocs check: `bot-protection-interference` (and `auth-gate-detection`).
2. **robots.txt allows everything except `/api/`:**
   ```
   User-agent: *
   Allow: /
   Disallow: /api/
   ```
   So the site *invites* crawling in robots.txt while the challenge blocks non-JS readers.
3. **Sitemap is readable:** `https://www.dpsnc.net/sitemap.xml`, 1,402 URLs
   (774 `/documents/…`, 338 `/o/…` school/department sections, 285 `/page/…`).
   URL pattern (`/o/`, `/page/`, `/documents/`, `/live-feed/`) suggests a hosted school CMS.
4. **Only 16 organizations have sections on dpsnc.net** (e.g. Northern, Riverside, Durham School
   of Technology, Lakewood MS, Lyons Farm Elementary, Transportation). **Durham School of the
   Arts is not among them**, so most school info presumably lives on separate school sites.
5. **Possible stale-page signal:** the newest lottery page is
   `/page/2026-27-lottery-application-information/` (sitemap lastmod 2026-12-14). Either it
   now holds 2027-28 info under an old-year URL, or the 2027-28 info is elsewhere. Check in
   ground truth (question enr-01).
6. Calendar pages exist for 2025-26, 2026-27, and 2027-28 (`/page/2026-2027-district-calendars/`,
   `/page/2027-2028-district-calendars/`).
7. Bus stop lookup appears to use Edulog (`/page/edulog-faqs/`).

## Implications for the plan

- Ground truth must be checked by hand in a browser (or captured from the owner's browser).
- Record, per AI answer, whether its citations point to dpsnc.net, a school site, or a third
  party. A pattern of third-party citations would fit finding 1.
- Finding 1 is a candidate high-impact DPS recommendation, but confirm first (e.g. whether
  Googlebot gets content, and whether AI assistants still cite dpsnc.net pages).
