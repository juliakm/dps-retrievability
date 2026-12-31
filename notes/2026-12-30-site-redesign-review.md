# Rubber-duck review of the redesign plan (Codex CLI 0.180.0, read-only, 2026-12-30)

Reviewer read notes/2026-12-30-site-redesign.md, runs/exports/site-data.json and site/src/pages/.

1. Question-first, but still too chart-first.
   - Parents: official answer and link above the AI verdict; free-text search; school names; prominent
     locator link; Spanish summary at launch; drop the imagined survey counts (false precision).
   - DPS staff: ranking fixes by question count rewards what was sampled. Add severity, confidence,
     responsible organization, effort, and how to verify the fix worked.
   - Portfolio: show the judgment on the site: missing info vs hard-to-find info vs AI error despite
     good info. Keep scoring disclosure and corrections. Drop the model comparison table; keep tool
     names as provenance.
2. Question board is a good secondary view, a weak hero (33 rows, 231 dots, 66 ranks). Sorting by
   wrong hides the more common problem: incomplete answers. Lead with a concrete finding
   ("Six of seven answers missed the year-round teacher workdays"), then a searchable directory by
   topic with text summaries ("1 right · 5 partly right · 1 wrong"); dots and ranks as expandable
   evidence. School assignment gets its own entry point.
3. Risks: 7 answers from 3 tools with unequal sampling are not 7 independent observations; Google n=1.
   enr-05 and ops-06 unverifiable: separate status. Agreement 31/40 (kappa 0.45), 260 drafts unchecked:
   hand-review every featured finding. Freshness agreement 19/40: avoid a standalone "Out of date"
   badge. Date the study separately from source checks; corrections process. Park addresses as
   proxies. Search rank is visibility, not cause; separate DPS-controlled problems from third-party
   and AI failures. Account for all 145 school-assignment observations.
4. Stronger story: finding the right page doesn't guarantee the right answer.
   - cal-05: official page rank 1 on Google; all 6 chatbot runs found it and still omitted year-round
     workdays. Keep the original question wording.
   - cal-03: rank 46 on DPS search, yet 7/7 correct.
   - gov-01, gov-02, gov-04: 21/21 correct though absent from default DPS search.
   - ops-04: DPS search rank 1, yet one answer pointed to a retired portal while citing four DPS pages.
