# DPS Retrievability Evaluation — Plan

**Goal:** Measure how well AI assistants, web search, and the DPS website's own search answer
real parent questions about Durham Public Schools. Publish the results as a website that
(a) DPS administrators can act on and (b) works as a portfolio piece.

**Audiences:** DPS web/communications staff and administrators (what to fix and why) and
portfolio readers (methodology and rigor).

**Status:** Planning. Revised 2026-12-29 after an independent review (see `PLAN-REVIEW.md`).

---

## 1. Systems under test

| System | How it's queried | Automation |
|---|---|---|
| ChatGPT | OpenAI Responses API, `gpt-6-luna`, built-in `web_search` tool | Automated |
| Claude | Anthropic Messages API, `claude-haiku-5-5`, basic `web_search_20250305` tool (the newer dynamic-filtering tool returned no citations in testing) | Automated |
| Gemini | **Out of the pilot.** Grounded API terms conflict (see Open items), and Google is already represented by Google Search | — |
| Google search | Project owner searches by hand. The agent may capture the results page already on screen (Orca Computer Use); it never runs searches itself | Manual search, assisted capture |
| dpsnc.net site search | Same as Google: searched by hand, capture assisted | Manual search, assisted capture |

**Why Google is searched by hand:** Google has no self-serve web search API for new
customers (the Custom Search JSON API shuts down 2027-01-01). Third-party SERP APIs scrape
Google against its terms, and Google is suing SerpApi over this. Searches by a person in a
normal browser avoid both problems and match what parents actually see.

**Manual search protocol:** signed out, private window, same browser and location (Durham,
NC) for every query, en-US, no extensions that change results. Each capture records the query,
time, top 10 organic results with snippets, any AI Overview or other modules, and a
full-page screenshot. If Google shows a CAPTCHA, stop for the day.

**Later phase:** ask DPS for Google Search Console data (real queries, impressions, and
rankings for dpsnc.net). That is Google's own data and would also help pick future questions.

**Same conditions for every system:**
- Send the identical, verbatim prompt as the main condition. Short keyword versions for
  search are a separate, labeled experiment.
- Freeze and record: endpoint, model and version, tool settings, prompt wrapper, locale
  (en-US), location (Durham, NC where supported), and a clean session for each query.
- Record whether the system actually searched (when observable), errors, retries, and the
  result layout.
- Run all systems for a question within the same short time window.

**Model choice (decided 2026-12-29):** cost-effective models from each provider's lower tier.
`gpt-6-luna` is the ChatGPT Free default per OpenAI's help center (one help page says GPT-5.6
Luna, so recheck before each run). Claude Free offers Sonnet and Haiku; `claude-haiku-5-5` was
chosen for price. The methodology page names exact models, notes that consumer apps add their
own system prompts and features, and that results may differ from paid tiers. A study update
can add higher-tier models as a "ceiling" comparison.

**Local model (dropped 2026-12-29):** a no-web Gemma baseline and a scoring pre-check were
tried and dropped: slow (~1–2 min per answer), not a system parents use, and the ChatGPT and
Claude citations already show whether they reach DPS pages. `runners/local_runner.py` is kept
as an optional tool.

**Batch APIs:** not used for the main runs, so all systems answer within the same short window.
Anthropic's batch API supports web search (tokens 50% off, search fees not discounted), so it's
an option for repeat checks where timing doesn't matter.

**Cost:** about $0.01 per web search plus tokens. Estimated full run (33 questions + 24
address cases, 3 executions each, ~171 answers per system): ChatGPT ~$6, Claude ~$2–5 (practice runs cost about 1 cent per answer).
Hard cap per run: $35 per provider (`RUN_BUDGET_USD_*` in `.env`).

**Consumer apps:** API answers can differ from the chat apps parents use. Any manual
spot-checks in consumer apps are reported separately, not mixed into the main results.

Each execution records: the question ID, system, configuration, timestamp, raw answer,
cited URLs, and for search systems the top 10 organic results, snippets, and any AI summary
or other modules (stored separately).

## 2. Question set

**Size:** About 33 distinct questions (intents) for the pilot. Every intent carries equal weight
in reporting, however many prompt variants it has.

**Provenance:** The questions are written by us and labeled as such. Where possible,
validate topics against DPS published FAQs or ask family-facing staff for common topic areas
(aggregate only, never individual parent messages). Document selection rules and assign
difficulty *before* testing.

**Categories and examples:**

*Calendar / dates*
- "When are the school holidays for Durham School of the Arts this year?"
- First and last day of school. Traditional vs. year-round calendars.
- Early release days, teacher workdays.

*Enrollment / choice*
- Magnet lottery application window and deadlines.
- How to enroll a new student and which documents are required.

*Operations*
- Bell times for a specific school.
- How to find my child's bus stop. How do I sign up for the bus?
- Inclement weather / closing announcements.

*Contacts / governance*
- Principal of a specific school; main office phone number.
- When the next school board meeting is.
- "How do I contact my child's teacher at {school}?" (Asks for the process, not a named
  teacher's details, so no individual's contact info gets published.)

*Deliberate edge cases*
- Schools with similar names.
- A process whose final step is private (e.g. a parent portal login).
- Ambiguous prompts. These are scored separately on whether the system asks a good
  clarifying question or states its assumption.

**Language:** English only for the pilot, stated as a limitation. A Spanish subset reviewed
by a bilingual reader is a possible later phase.

## 3. Address lookup stress test (Durham parks)

Kept separate from the main question set so it can't outweigh other categories.

- **One park per Durham ZIP code** (27701, 27703, 27704, 27705, 27707, 27712, 27713), chosen
  by hand from the City of Durham Parks & Recreation list, plus optional extras such as a
  boundary case. No Google Places data, so no Places storage restrictions apply. ZIPs and
  coordinates come from the U.S. Census Geocoder.
- Include at least one park near an attendance-zone boundary.
- Each park is a public address, so no one's home address is published.
- Prompt: "What is my local school? My address is {park address}." Correct answers come
  from the official DPS assignment locator for each school level and the pinned school year.
- Label results as "what the official locator returns for this address," because a park
  entrance doesn't prove residential eligibility. Record any rejected addresses.
- A safe referral to the official locator counts as an acceptable answer when the system
  can't resolve the address.
- Report this test as its own panel, with addresses, levels, and execution counts shown
  separately.

## 4. Ground truth (frozen before testing)

For each question, write an answer spec in `data/ground_truth/` **before** any system is run:

- Exact prompt text and the run's cutoff date and time (Eastern).
- Which school year or enrollment cycle "this year," "next," etc. refers to.
- School and grade level, where relevant.
- **Required facts** (must appear), **acceptable alternatives**, and **disqualifying
  errors** (e.g. a wrong deadline even if the steps are right).
- **Source precedence** when sources conflict (e.g. the district calendar wins over a school
  page, unless the school is on a different calendar).
- Evidence: official URL, page or PDF location, date checked, and a short excerpt or hash.

A second reader checks the specs for high-stakes items (dates, deadlines, assignments).
After collection, re-check every source. Any item whose source changed or can't be resolved
is set aside, with the count shown on the site.

## 5. Scoring

**Human scoring for the pilot.** The pilot is small enough to score by hand, which also
avoids having one tested model grade another.

- Two people independently score a cross-section chosen in advance (across systems and
  categories) before resolving differences. Publish their agreement and a disagreement
  table.
- Later, if scoring is automated: exclude the tested model families from judging, and check
  the judge against a separate random human audit.

**AI answer score (per execution):**
1. **Correctness:** correct / partly correct / wrong, based on required facts and
   disqualifying errors.
2. **Response type:** answered / appropriate referral / refusal / unsupported guess /
   execution error.
3. **Citation support:** for each key claim, does a cited page actually support it? Scored
   separately from whether the source is official.
4. **Freshness:** correct year, stale, or not applicable.

**Search score (separate panel, never mixed with AI answers):**
- Relevant destinations are defined in advance per question (official pages, working
  official tools, authorized external portals).
- First relevant result at rank 1 / 3 / 10, checked by opening the landing page.
- Whether the snippet itself contains the answer (reported, not required).
- Organic results counted consistently. Duplicates, AI summaries, and other modules recorded
  separately.

**Repeats and consistency:**
- Fixed in advance: 3 executions per question per AI system.
- Average correctness within a question first, then aggregate by category.
- **Consistency** = share of answer pairs that agree on the required facts. Refusals are
  shown separately. Being consistently wrong is reported as such.
- Search: one run, plus a repeat on another day. Changes in first relevant rank are
  reported separately, since they mix ranking noise with content changes.
- Always show raw counts, per-question ranges, and missing executions.

## 6. Diagnosis and fix suggestions

Don't assume DPS caused every miss. Each failure gets a record with:

- **Observed failure:** what went wrong.
- **Evidence:** URLs, ranks, dates, excerpts.
- **Suspected cause.**
- **Confidence:** high / medium / low.
- **Owner:** DPS district site / individual school / AI or search vendor / ambiguous
  question / unknown.

Compare successes and failures that rely on the same source page. If a system answered
correctly from a page, that page probably isn't the problem.

Possible DPS-side causes to check:
- Answer only in a PDF or image (calendar PDF, scanned flyer)
- Answer only in a JavaScript-only tool, which crawlers can't use
- An old page (prior year) ranks above the current one, with no redirect or "outdated" label.
  Show both dated URLs and their ranks.
- Inconsistent info across the district site and the school sites
- No page title or heading that matches how parents phrase the question
- Missing structured data (e.g. schema.org `Event` for calendar dates)
- Site search problems: no results, poor ranking, or documents instead of answers

**Fixes:** Only DPS-owned causes with medium or high confidence become recommendations. Rank
them by impact on families, number of distinct questions affected, strength of evidence,
and effort. Each fix gets an owner and a retest step (rerun the same queries after the fix).
Publish fewer fixes if the evidence supports fewer.

### 6a. Page-level audit with AFDocs (small, supporting role)

Use [AFDocs](https://github.com/agent-ecosystem/afdocs) only where it fits:

- Run it only on the frozen list of ground-truth source pages (`--urls`), not a site crawl.
  Pin the AFDocs package version and spec version.
- Relevant checks: bot protection / auth gates, rendering strategy (server-rendered vs.
  empty JavaScript shell), page size and truncation, section-header quality, HTTP status
  codes and redirects.
- Treat results as **leads to check**. Verify any suspected rendering problem by hand
  (initial HTML vs. rendered page) before it appears in the diagnosis.
- Don't use AFDocs scores or weights to rank DPS priorities. Those weights are for coding
  agents, not parents. Developer-docs checks (code fences, markdown parity) are left out.
- A login-protected portal may be working as intended. Don't recommend removing
  authentication.
- PDFs, tools, and external hosts that AFDocs can't assess are listed separately.
- A full-site sample run is deferred until after the pilot.

## 7. Website

- **Stack:** Astro static site, deployed to GitHub Pages. Built from an allowlisted export of
  results, not raw run data.
- **Address:** https://juliakm.com/dps-retrievability/. The portfolio (`juliakm/juliakm.github.io`,
  custom domain juliakm.com) automatically serves any project repo with Pages turned on at
  `juliakm.com/<repo-name>/`.
  - Astro config: `site: 'https://juliakm.com'`, `base: '/dps-retrievability'`. Every
    internal link and asset uses the base path.
  - Deploy with a GitHub Actions workflow (as `awards-patterns` does), not the legacy branch
    build.
  - The repo must be public for free Pages hosting. It stays private until launch.
- **Portfolio card:** at launch, add an entry to `_data/projects.yml` in the portfolio repo,
  matching its library-catalog card format, e.g.:
  ```yaml
  - title: Can Parents Find It? Durham Public Schools Answers in AI and Search
    url: /dps-retrievability/
    code: https://github.com/juliakm/dps-retrievability
    year: 2027
    call_number: [025.04, KUL]
    summary: An independent test of how well ChatGPT, Claude, Google, and the DPS site search answer common parent questions, with evidence-based fixes for the district.
    subjects:
      - Durham Public Schools (N.C.)
      - Information retrieval—Evaluation
      - Artificial intelligence
      - Web sites—Design
  ```
  Title, summary, and call number are drafts to settle before launch.
- **Look:** consider sharing typography and colors with juliakm.com so the project feels part
  of the portfolio, while keeping the "independent, not affiliated with DPS" notice prominent.
- **Pages:**
  - Overview: separate panels for AI answer correctness, search success, and the address
    stress test, plus the top verified fixes
  - Question pages: each system's result, scores, ground truth with source, and diagnosis
  - Recommendations: verified fixes with owner, evidence, and retest step (for DPS staff)
  - Site audit: AFDocs findings that were confirmed by hand
  - Methodology: systems and configurations, dates, rubric, scorer agreement, AFDocs version,
    limitations
  - Trend view: only once runs can be matched on prompts, sources, and configurations
- **Claims match the sample:** show the sample size next to every percentage, report per
  question and per category, and avoid broad claims like "ChatGPT is X% accurate on DPS."
- **Safeguards so wrong answers don't spread:**
  - Every page says it's independent (not affiliated with DPS), shows the date checked, and
    links to the official source.
  - Risky wrong answers (deadlines, contacts) are summarized, not reproduced word for word.
  - AI answers are labeled as AI-generated, with their cited sources shown as clickable links.
  - Review exported text and links for personal data. Strip tracking parameters.
  - Pages show an "as of" date and are marked stale after the school year ends.
  - Correction contact and a named maintainer.
  - No DPS factual review or approval (owner decision 2026-12-30: independent data exploration). Document any corrections.
- Accessible and mobile-friendly. Charts follow the dataviz skill.

## 8. Project layout

```
dps-retrievability/
  data/            questions.yaml, addresses.yaml, ground_truth/
  runners/         API runners (openai, anthropic)
  captures/        manual search captures (google, dps_site): screenshots + structured results
  scoring/         rubric, scoring sheet export/import, agreement stats
  runs/            timestamped raw results (git-ignored) + allowlisted exports
  site/            Astro site
  scripts/         run_all, export, build
```

Python for runners and scoring, Astro for the site. AFDocs needs Node.js 22+; its JSON
output goes in `runs/<timestamp>/afdocs/`. API keys go in `.env` (never committed). Raw run
data stays out of Git.

## 9. Milestones

1. **Terms and setup:** check provider and site terms (Open items), git repo, project layout,
   `.env.example`. Inspect the dpsnc.net search flow by hand.
2. **Data:** park list (from the project owner), about 33 questions, frozen answer specs.
3. **Cost check:** run 2 questions end to end, measure API, search, and scoring cost, then set
   the run budget and retry limit.
4. **Runners and captures:** Claude end to end, then ChatGPT. Test the manual capture flow on
   one Google query and one DPS site query, then capture the rest.
5. **Scoring:** human scoring, double-scored cross-section, agreement stats.
6. **Diagnosis:** failure records, AFDocs on source pages, verified fix list.
7. **Site:** overview and question pages, then recommendations and methodology.
8. **Publish:** the write-up for DPS and the portfolio case
   study. Make the repo public, turn on Pages (Actions), check
   juliakm.com/dps-retrievability/ loads, then add the card to the portfolio's
   `_data/projects.yml`.

## Run rules

- Budget and retry limits are set after the milestone 3 cost check, and runs stop at the cap.
- Serial requests with a conservative delay to any DPS host. Stop on blocks, challenges, or
  rate limits, and never bypass them.

## Open items

- **Gemini (checked 2026-12-29, terms effective 2026-03-23):** The Gemini API "Grounding
  with Google Search" terms say grounded results may be shown only to the end user who
  submitted the prompt, and may not be cached, analyzed, or syndicated. Text may be stored
  for up to 2 years only to tune display in your own app or as user chat history. That
  rules out storing, grading, and publishing grounded answers. The terms say nothing about
  benchmarking. **Decision:** leave Gemini out of the pilot, and explain why on the
  methodology page. Google is still represented through Google Search. Revisit later
  (consumer-app spot checks or written permission from Google). Not legal advice.
- **Google Places (checked 2026-12-29):** Names and addresses from Places can't be stored or
  republished. Resolved: the project owner supplies the park list by hand, so no Places data
  is used.
- **Google search (decided 2026-12-29):** searched by hand, so no SERP provider is needed.
- **OpenAI and Anthropic (checked 2026-12-29):** Both allow this project. The customer owns
  outputs under both. OpenAI's Usage Policies (effective 2026-12-17) explicitly permit "model
  evaluation and benchmarking." Anthropic's terms (Commercial Terms effective 2025-06-17,
  Usage Policy effective 2026-12-08) don't mention benchmarking. Conditions to follow:
  - Show cited sources as clickable links wherever an answer is displayed (both providers'
    web search docs require this).
  - Label published answers as AI-generated, review each one by hand before publishing, and
    note that factual claims should be checked against official sources.
  - Never use scores or rankings to train or tune a model (OpenAI training restriction).
  - Don't imply any partnership with OpenAI or Anthropic (OpenAI "No Publicity" clause).
  - Make sure wrong answers are clearly labeled wrong, so the site doesn't spread misleading
    information about DPS (Anthropic Usage Policy).
  - Save copies of the terms versions relied on, in `docs/terms/`, since both can change.
  Not legal advice.
- dpsnc.net site search is done by hand, so it needs no automation terms check.
- API keys needed: OpenAI and Anthropic (both set up and checked 2026-12-29).
- Decide whether to name the systems in the DPS-facing version, or frame it around fixes only.
