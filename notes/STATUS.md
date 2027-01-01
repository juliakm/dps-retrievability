# Project status (handoff note)

Last updated: 2027-01-01. Read this first in a new session, then `PLAN.md`.

## Decisions so far

- **Systems:** ChatGPT (`gpt-6-luna`, OpenAI Responses API + `web_search`), Claude
  (`claude-haiku-5-5`, basic `web_search_20250305`; the dynamic-filtering variant returned no
  citations). Local Gemma was tried and **dropped** (slow, not something parents use);
  `runners/local_runner.py` is kept as an optional tool.
- **Out:** Gemini (grounding terms forbid storing/analyzing/publishing), SERP APIs (scrape
  Google against its terms). Google and dpsnc.net site search are **searched by hand** by the
  owner, and the agent may help record results already on screen.
- **No batch APIs for main runs:** savings under $1 per run (search fees aren't discounted), and
  batches break the "same time window" rule.
- **Budget:** cap per provider per run from `.env` (`RUN_BUDGET_USD_<PROVIDER>`, falls back to
  `RUN_BUDGET_USD`). Claude practice runs cost ~1 cent per answer.
- **Blind testing:** runners refuse real questions until every case's
  `data/ground_truth/<id>.yaml` has `status: frozen`. Use `--practice` (non-DPS questions in
  `data/practice_questions.yaml`) for development.
- **Never** read `.env` or print keys. Never bypass the dpsnc.net "Client Challenge."
- **Hosting:** juliakm.com/dps-retrievability/ via GitHub Pages (Actions), repo
  `juliakm/dps-retrievability` (private until launch). Add a card to the portfolio's
  `_data/projects.yml` at launch.
- **Git:** commits as Julia Kulla-Mader with the GitHub noreply email (repo-local config).

## Done

- Plan + independent review (`PLAN.md`, `PLAN-REVIEW.md`), site survey (`notes/2026-12-29-site-survey.md`)
- 33 questions + address test (`data/questions.yaml`), 8 parks (`data/addresses.yaml`)
- Ground-truth spreadsheet `data/ground_truth/ground_truth.xlsx` (owner fills yellow columns, saves as .xlsx;
  team runs `uv run scripts/ground_truth_sheet.py import`). Reviewed by Codex (`SHEET-REVIEW.md`).
  Specs statuses: todo → drafted / unverifiable → checked (second read) → frozen. Disqualifying
  errors were prefilled from watch_for and must be reviewed before freezing.
- uv / Python 3.12 env, tests (`uv run pytest`)
- Key checks (`scripts/check_anthropic.py`, `scripts/check_openai.py`): both keys work
- Runners for Claude, ChatGPT (and optional local model), tested on practice questions

## Next

1. ~~Ground truth~~ FROZEN 2026-12-30: 57 specs (55 drafted, 2 unverifiable: enr-05, ops-06).
   Notes for later: Numbers exports add an 'Export Summary' tab (harmless) and auto-link URLs; the
   importer uses visible link text, keeps extra words as `how_found`, and skips unchanged frozen rows.
   The city locator link doesn't encode the address, so the park address is the record.
2. ~~Cost check~~ done 2026-12-30 (cal-02, svc-01, 3 repeats): Claude $0.13 for 6 answers (~$0.022 each),
   ChatGPT $0.17 (~$0.021 simple, ~$0.033-0.044 process). Full run (57 cases x 3) est. ~$4 Claude + ~$5 ChatGPT.
   Export rule to add: ChatGPT cites signed S3 PDF links (X-Amz-Credential etc.); strip query strings before
   publishing. Run with `uv run python -m runners.<provider>_runner`.
3. Full runs DONE 2026-12-30: runs/2026-12-30T1051-full1-anthropic (171 answers, $3.17) and
   -openai (171, $5.72), no errors. Manual captures in progress (captures/QUERIES.md ticks itself;
   `uv run scripts/capture.py <id> google|dps`). Google pages sometimes come back with Spanish labels.
   Export rule to add: redact staff email addresses from captured answers before publishing
   (the gov-04 Google overview names two Lyons Farm teachers with their emails). Check the AI runs too.
   Manual captures DONE 2026-12-30: 34 Google + 34 DPS site search (captures/google, captures/dps;
   `uv run scripts/capture.py reparse` re-reads saved page text). DPS search always reports 50 results
   (likely a cap). It misses pages whose titles use other words than parents do (Lottery Notification,
   ESL Registration Center, Multilingual Resource Center, Advanced Academics, Infinite Campus), and the
   default district filter hides school-site answers (gov-01, gov-02, gov-04, ops-02 school pages).
   DPS search finding (owner confirmed 2026-12-30, no filters chosen): searching from the dpsnc.net
   home page applies Schools = 1 selected (`secondary_organizations=25110`) on its own, so only
   district-site results appear (cal-01: 50/50 district, none from DSA's school site). Results also
   rotate by type (page, live feed, event, news) instead of by match, e.g. a board meeting at #3
   for a holiday question.
4. Scoring (started 2026-12-30). Owner chose: blind sample first, then Claude drafts the rest.
   `uv run python -m scoring.sheet sample|blind|import-blind`. Sample fixed in scoring/sample.json
   (seed 20261230; 16 Claude, 16 ChatGPT, 8 Google; unverifiable cases left out). Owner scores
   scoring/work/blind-sample.xlsx (git-ignored: holds answer text) without seeing drafts or systems;
   Claude's drafts must be written without seeing those scores; then publish agreement.
   Disclose on the methodology page: a Claude model drafted scores; Claude is a tested system.
   Status: DONE 2026-12-30. Blind round (agreement.json: correctness 31/40, kappa 0.45); rules
   clarified after it (scoring/RUBRIC.md); Claude drafted the other 336; owner checked the 56
   drafted wrong/partly correct and changed none; the 280 drafted correct were accepted
   without a row-by-row check. Final scores: scoring/scores.json (source field says which is
   which; review_scope says it in words). Disclose this on the methodology page.
   Spot check (2026-12-30): owner blind-scored 20 random unchecked drafts (spot_sample.json,
   seed 20261231). Correctness 18/20 agree (spot_agreement.json). Disagreements led to
   corrections.json: ops-03 Claude r1-r3 (retired bus-stop tool) and svc-01 ChatGPT r3.
   Publish the spot-check result next to the blind-round agreement.
   Google overview sources (2026-12-30): the tree has link titles, not URLs. ai_overview.sources
   resolves 118 of 176 (53 to a page breadcrumb, 64 to a site's base domain, 1 bare domain);
   58 are Google's own link text and stay "unresolved". Exact URLs would need new searches,
   which would change the answers, so don't. Citation analysis for Google is domain-level.
   Source re-check (2026-12-30, PLAN.md section 4): owner re-opened every answer-key source
   (40 rows: 32 questions + 8 park lookups; ops-06 has no source). All same; 0 set aside.
   data/ground_truth/recheck.json. Site shows "0 of 57 questions set aside".
   Reporting decision (2026-12-30): address questions are left out of headline accuracy and
   reported per system as (1) named-school accuracy and (2) locator referral rate; see
   scoring/RUBRIC.md. Methodology page explains the park addresses (privacy) and their effect.
5. Diagnosis (done 2026-12-30): scripts/evidence.py -> data/diagnosis/evidence.json; records
   data/diagnosis/records.yaml (D01-D17; owner hand-checked D07-D10, D17); ranked DPS fixes in
   data/diagnosis/recommendations.yaml (8). AFDocs (done 2026-12-30): scripts/afdocs_run.py, afdocs 0.24.0 / spec v0.6.0, 29 pages;
   data/diagnosis/afdocs/{report.json,findings.yaml,not_assessed.json}. Confirmed by hand: content
   only in a JS data blob (D18, new); canonical links fine (D06 closed, low). D18 is a site-audit
   finding, not in the ranked fixes (no wrong answer traced to it) unless the owner wants it.
6. Astro site (started 2026-12-30): site/ (Astro 7.5.5, base /dps-retrievability). Data comes from
   `uv run scripts/export.py` -> runs/exports/site-data.json (committed; full text only for correct
   answers, staff emails redacted, fails if any are left). Build: `cd site && npm run build`
   (62 pages). Preview: `npx astro preview --port 4329`.
   REDESIGN (2026-12-30): follow notes/2026-12-30-site-redesign.md sections 4-6 (question-first,
   Diagnosis/Evidence/Action fixes, owner decisions, tone) and -review.md. Site audit page dropped.
   TODO, in order:
   a. DONE: trailing Google overview UI stripped in parse_google (quiz, map, footer, offers); only tails removed.
      map UI "Expand map Map data ...", "AI can make mistakes...", "Web results", follow-up offers
      "If you want..."/"Let me know..."): affects cal-01/04/05, enr-02/03/04/06/07, svc-02, addr-01,
      ops-06/07, edge-01/02, gov-03, svc-03. Fix in capture.py parse_google or export; check only the tail goes.
   b. DONE (correction logged). cal-05 Claude r1 blind score (partly correct, stale, serious error) predates adding Sept 30 to
      the key. Ask owner: correction to freshness current / disqualifying no (keep blind score in agreement).
   c. Owner reviews public summaries (blind-row notes may be outdated) before launch.
   d. Screenshot remaining pages (recommendations, site audit, methodology, addr-01, gov-04, light, mobile).
   e. GitHub Pages workflow (workflow_dispatch only while repo is private). Corrections contact.
7. Redesign built (2026-12-30, commit 3416420): pages are Findings (home), Questions, School assignment,
   What would help (fixes), Method. Type-only header; first person ("I"), plain, not braggy.
   Google rank matching fixed in evidence.py (top 3: 26 of 32, was 21).
   Still to do: owner reviews data/diagnosis/fix_cards.yaml and the answer summaries; owner edits
   home page copy; screenshots of school-assignment and method pages; Pages workflow (manual only);
   corrections contact.
   2026-12-30: a plain curl of https://www.dpsnc.net/page/faqs returned a "Client Challenge" (bot
   protection). Stopped; did not retry or work around it. Earlier plain fetches (AFDocs) met none.
   dpsnc.net documents are served from files-backend.assets.thrillshare.com (Apptegy), seen in
   answer-key sources and AI citations.
8. Method page expanded (2027-01-01, branch method-details): sections for repeated runs, scoring rubric
   and blind checks. Question counts explained at method/#counts: 33 asked; 32 for search (ops-06 has no official page);
   31 scored (also leaves out enr-05, which has a page but no date). The page now discloses the later changes to two
   blind scores (cal-05 Claude r1, ops-03 Claude r2), the Sept 30 answer-key fix, and the ops-03 Claude r3 correction.
