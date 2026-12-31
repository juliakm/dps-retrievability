# DPS retrievability pilot review

29 December 2026 · Ranked by risk to publication, validity and usefulness to DPS.

## 1. Gemini grounding terms put the proposed benchmark at risk

The [Gemini API terms](https://ai.google.dev/gemini-api/terms) restrict analysis, automated collection and reuse of Google Search grounded results and tie display to the requesting user. Limited storage exceptions do not establish permission to archive responses, send them to judges and publish comparisons. A private run already raises the issue.

**Change §§1, 7–9 and Open items.** Before collection, record the applicable agreement for each provider and check benchmarking, retention, third-party grading, excerpts, attribution and redistribution separately. Omit grounded Gemini unless permission covers this workflow. Check the SERP vendor's rights to supply and republish results too. Keep raw data outside Git and build from an allowlisted export.

## 2. The plan assumes DPS caused every miss

A current, clearly labeled page can rank first while an assistant invents a date. Even a missing citation tells us little about which pages the system read. Assigning blame to DPS or recommending a CMS change on that evidence undermines credibility with staff.

**Change §§6–7.** Separate observed failure, supporting evidence, suspected cause, confidence and owner. Allow vendor, district, school, ambiguous question and unknown. Compare successes and failures on the same source. For a suspected stale page, show both dated URLs and ranks, suggest an archive banner, then retest the same queries. Rank fixes by family consequences, affected distinct tasks, evidence and effort. Publish fewer than five if warranted.

## 3. Search visibility and answer accuracy cannot share a leaderboard

A locator at rank one may be the best possible result even when its snippet contains no assignment. A fluent answer may give the wrong school despite citing that locator. The overview promises system accuracy while the pilot disclaims system comparisons.

**Change §§1, 5 and 7.** Publish separate panels for assistant answer correctness and search success at ranks 1, 3 and 10. Predefine relevant destinations per task, including working official workflows and authorized external portals. Inspect landing pages. Count organic links consistently, specify duplicate handling and record snippets, AI summaries and other modules separately. A shared parent-success measure would require observing completion under a fixed time or click budget.

## 4. A URL and check date cannot settle disputed answers

“This year” on December 29 could mean calendar 2026 or school year 2026–27. A lottery deadline may concern 2027–28. A rescheduled meeting or conflicting school and district calendars can change the verdict after collection.

**Change §§2, 4–5.** Freeze exact prompts, Eastern cutoff, relevant enrollment cycle, school, grade, required facts, acceptable alternatives and source precedence before testing. Preserve dated evidence with page or PDF location and permitted excerpts or hashes. Have a second reader check consequential items. Recheck after collection and quarantine changed or unresolved items with visible counts. Score deliberately ambiguous prompts separately for appropriate clarification.

## 5. Thirty correlated lookups could dominate a twenty-question pilot

Ten parks times three school levels already exceed the proposed total. A park entrance may geocode inside a zone without establishing residential eligibility. A popularity ranking gives little geographic coverage. [Places policies](https://developers.google.com/maps/documentation/places/web-service/policies) also restrict storing returned fields, including for a reusable address file.

**Change §§2–5.** Treat assignment as a separate stress test. Use independently sourced public fixtures with documented reuse rights, verify each grade and year in the official locator, and label results as locator outputs only. Record rejected addresses and score safe referral when unresolved. Never substitute a polygon estimate for a disputed answer. Report template, address and execution counts separately and weight distinct intents equally.

## 6. Incorrect answers could become public guidance

A search visitor may land directly on a stale deadline or fabricated contact. Raw outputs may expose personal details, bus stops or identifying URL parameters despite safe prompts. An independent portfolio page may look official.

**Change §§7–9.** Lead every detail page with independent status, date checked and a live official verification link. Summarize risky errors without reproducing actionable misinformation. Review exported text, metadata and links for personal data, strip tracking parameters and exclude private workflows. Add expiry dates, a correction channel and a named maintainer. Offer DPS a factual review before launch and document corrections.

## 7. Two model judges can agree on the same mistake

With three tested providers, a fixed pair overlaps the tested families. Removing names leaves style clues. Reviewing disagreements and partials disproportionately biases pooled human agreement. Official-domain citations can lead to unrelated material.

**Change §5.** Use human scoring for the pilot. Independently double-score a prespecified cross-section across systems and categories before adjudication. Publish initial counts and a disagreement table. Define mandatory facts and disqualifying errors, such as a wrong deadline despite correct application steps. Grade citation support per claim separately from authority. Allow freshness to be inapplicable. Distinguish appropriate referral, refusal, unsupported guess and execution error. If automating later, exclude the tested family and evaluate judges on a separate random audit.

## 8. The proposed systems may answer different questions under different conditions

Brave results cannot stand in for Google. An API with search enabled may answer without searching. A long conversational query may disadvantage keyword search, while manually optimizing only one system changes the test.

**Change §§1–2 and 8.** Name the actual endpoint, model and retrieval configuration. Use identical verbatim prompts as the main condition and paired short queries as a separate experiment. Freeze locale, Durham location where supported, language, device, clean session, prompt wrapper and tool settings. Record unsupported controls, actual tool use when observable, errors, retries and result layout. Interleave systems within a short window. Keep consumer spot checks separate.

## 9. AFDocs measures documentation features, with limited explanatory power here

The [AFDocs CLI](https://afdocs.dev/reference/cli) supports curated URLs, but deterministic selection depends on the discovered URL set. New school pages can change the sample. A coding-agent weight for markdown or llms.txt has no demonstrated relationship to a parent's success. A protected portal may be working as intended.

**Change §6a and §9.** Defer site scoring. If retained later, pin the package and spec, freeze a URL manifest, distinguish site checks from page checks and record unsupported PDFs, tools and external hosts separately. Compare matched hits and misses. Verify suspected rendering problems manually against initial HTML and the rendered page. Treat checks as hypotheses and exclude spec weights from district priorities. Preserve authentication.

## 10. The questions are plausible but their provenance is missing

The plan cannot establish frequency or representativeness from author-written English prompts. Generic tasks such as bus signup lack a school year or student scenario. Difficulty assigned after seeing answers would invite selective interpretation.

**Change §2.** Label prompts synthetic unless validated. Ask family-facing staff for aggregate recurring topics or use published FAQs. Document selection, exclusions and difficulty rules before testing. Include a process question with a private final step and a confusing school-name pair. Add a bilingual-reviewed Spanish subset if feasible or explicitly limit findings to English. Avoid collecting identifiable parent messages.

## 11. Repeat counts inflate precision and leave consistency undefined

Five repeats of one prompt provide one tested scenario. Identical wrong answers can be perfectly stable. A second day of search mixes ranking variation with content changes.

**Change §§5 and 7.** Fix repeat counts in advance. Average correctness within prompt before aggregating by intent. Show raw counts, per-prompt ranges and missing executions. Define consistency as the fraction of response pairs agreeing on normalized required facts, with refusals shown separately. Report changes in first relevant rank separately across days. Suppress trends until prompts, source versions and configurations can be matched.

## 12. Collection needs a stop rule and a cost ceiling

At 20 instantiated prompts, three assistants and 3–5 repeats mean 180–300 answers plus 360–600 individual judge calls and 80 search submissions across two days. Tool calls and retries add cost. A browser search may contact a separate vendor. [AFDocs throttling](https://github.com/agent-ecosystem/afdocs) does not establish permission or safe load.

**Change §§1, 6a, 9 and Open items.** Manually inspect the public search flow and actual hosts first. Review applicable terms and robots guidance per host, seek permission if unclear and use manual public searches where permitted. Test two queries for submission, pagination and empty-state capture. Use serial requests with a conservative delay and hard cap, stop on blocks, challenges or rate limits and never bypass controls. Measure token, tool, SERP and human review costs on two cases before setting a run budget and retry limit.

## Scope for pilot

Start with eight fixed English intents across calendars, enrollment, operations and governance. Run one permitted search-enabled API twice and manually record DPS search once per intent. Add manual Google results only if the intended use is cleared. Hand-score all answers, double-check consequential facts and publish a dated evidence table, methods and up to three verified fixes with owners and retest steps. Defer assignment stress tests, additional providers, automated judges, site crawling, trend charts and consumer-app comparisons until the pilot demonstrates a useful finding and a repeatable review process.
