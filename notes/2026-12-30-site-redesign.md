# Site redesign: question-first (draft, 2026-12-30)

## Owner direction (2026-12-30)

- As a parent, what matters is which questions got accurate answers and which got wrong ones. That is buried now.
- Don't measure the AI models against each other. Show where the accurate information lives and how to fix it.
- Drop the Site audit section.
- This is a long-term portfolio piece for data analysis and storytelling.

## 1. Imagined survey of 100 parents and community members

These are personas, not data. Don't publish them as research. The weights only set priorities.

| Group | n | Main question | Second question |
|---|---|---|---|
| Parents of current DPS students | 40 | "Can I trust what I get when I ask about X?" | "Where is the real answer?" |
| Families new to Durham or about to enroll | 15 | "Which school is ours? How do I enroll?" | "What deadlines am I missing?" |
| Multilingual / Spanish-speaking families | 10 | "Where do I get help in my language?" | Plain words; Spanish summary |
| Teachers and school staff | 10 | "What are parents being told?" | Which wrong answers they'll hear about |
| DPS communications / web / leadership | 10 | "What do we fix first, and how much work is it?" | Proof that it isn't one-off |
| Community members, board watchers, journalists | 10 | "Is the district's information easy to find?" | One chart they can share |
| Hiring managers / portfolio readers | 5 | "Can she frame a question, measure it honestly and tell the story?" | Method and decisions |

What most of the 100 want, in order:
1. **Look up my question.** Did the tools get it right? (about 65)
2. **The right answer and its official link,** dated. (about 60)
3. **The riskiest topics:** school assignment, deadlines, calendars. (about 45)
4. **What DPS should change** and which questions each fix helps. (DPS staff, board watchers, journalists: about 25)
5. **Which AI tool is best.** Few people ask this, and when they do it's mostly curiosity. It's a footnote, not the story.
6. **How it was measured.** Portfolio readers and skeptics (about 10); everyone else only wants a "how we checked" line.

What they don't want: model names as headings, percentages without counts, jargon ("disqualifying", "freshness", "n="), the site audit.

## 2. UX review

- **The unit is the question.** Parents arrive with a question, not a system. The home page is the question list. Every row says how the answers did and links to the official answer.
- **Inverted pyramid on every page:** verdict, then the right answer and its source, then the evidence, then the method.
- **The site must not turn into the next out-of-date source.** Each official answer shows "Checked December 30, 2026" and links to the DPS page. Wording: "check the official page; this was the answer on [date]".
- **Plain language** (about grade 8), with labels parents use: "Right", "Partly right", "Wrong", "Out of date". No "disqualifying".
- **Mobile first:** parents are on phones. Single column, rows that read top to bottom, no wide tables.
- **Three paths from the home page:** "Look up a question" (parents), "What DPS can fix" (staff), "How we checked" (method). The model comparison goes inside "How we checked".
- **Find a question:** filter by topic (calendar, enrollment, services, transportation and food, contacts), plus "show the ones AI got wrong" first.
- **Spanish:** at least a one-page Spanish summary and translated topic names. Ask the owner; it's extra work to do well.
- **Accessibility:** status is never color alone (word + icon), table views, keyboard focus, contrast.

## 3. Dataviz review

- **Hero: the question board.** One row per question (33) plus the school-lookup row. Each answer is a dot: 7 dots per question (ChatGPT 3 runs, Claude 3 runs, Google 1). The dots are grouped but not labeled by system, so the row reads "5 of 7 right" and doesn't become a model race. Hover/tap a dot to see which tool and run. Sort: most-wrong first. The question text is the label. A unit chart like this shows the small n honestly and is easy to share.
- **Two numbers per row that point to the fix:** "Official answer on Google: rank 2" and "on DPS search: not in top 50". A small rank marker (1 to 50, or "not found"), not a second color scale.
- **School assignment gets its own story block,** because it's the riskiest: AI tools named a school 86 times for 8 park addresses and 24 were the wrong school. The right answer lives only in the City of Durham map tool (D10). Chart: one stacked bar per answer outcome (right school / wrong school / sent to the locator), with counts, no model ranking.
- **Fixes: each fix shows the questions it touches** (small list of question chips) and the evidence chart from that question. Rank by how many questions and how risky.
- **Story arc for the home page (no heavy scroll effects):**
  1. A real example: "When do year-round students have teacher workdays?" A wrong answer, the right answer, and where it lives.
  2. The board: most questions are answered right; here are the ones that aren't.
  3. Why: the right answer is hard to find (DPS search ranks it low, the school filter hides school pages, last year's page outranks this year's).
  4. What DPS can fix, with the questions each fix helps.
  5. How we checked (one paragraph + link).
- **Consistency is a story too:** the same question asked 3 times got different scores 3 times for ChatGPT and 7 times for Claude (out of 33). "Ask again, get a different answer" is useful to parents. Show it in the dots, not as a separate chart.
- **Keep:** the validated diverging palette (blue right, gray partly, red wrong), labels and table views, selected dark mode.
- **Drop:** per-system accuracy bars on the home page, percentages without counts, the AFDocs/site-audit charts.

## 4. Proposed structure

| Page | For | Content |
|---|---|---|
| Home | everyone | Example, question board, school-assignment block, top 3 fixes, "how we checked" line |
| Question page (×34) | parents | Verdict; official answer, source link, checked date; can you find it (Google/DPS ranks); what AI tools said (dots, then short summaries); why it went wrong; the fix |
| What DPS can fix | DPS staff | Ranked fixes, each with its questions and evidence |
| How we checked | skeptics, portfolio | Method, scoring, disclosure (Claude drafted scores and is a tested system), agreement figures, per-system results table |
| (Spanish summary) | multilingual families | Optional |

Removed: Site audit page. D18 (content built by JavaScript) moves into "How we checked" as one sentence, or goes away entirely.

Portfolio framing lives on juliakm.com (a case study: problem, approach, decisions, what I'd change). The DPS site itself stays neutral and useful.

## Open questions for the owner

1. Spanish summary: yes or later?
2. Does the per-system table stay at all (in "How we checked") or go entirely?
3. Show which tool gave each answer on question pages (yes, small labels), or keep it fully neutral?

## 5. Fixes as Diagnosis / Evidence / Action (owner direction, 2026-12-30)

The fixes are the most valuable part, but they assume the reader knows dpsnc.net. Each fix
becomes one card (and its own page) with the same four parts. Readers include people who have
never opened the DPS website.

**Context (once, at the top of "What DPS can fix"):** a short, illustrated "How the DPS website
works": one district site (www.dpsnc.net) plus a separate site for each school
(for example riverside.dpsnc.net); the search box opens a search panel with filters; calendars
and menus are posted as pages and PDFs each year; school assignment lives in a City of Durham map.

**Card template**

1. **Diagnosis:** one plain sentence on the problem, then one sentence on why it matters to a family.
2. **Evidence:** what we searched or asked, what came back, and where the right answer was.
   A small table (question, what was typed, where the answer page ranked on DPS search and Google,
   what AI answers did), plus an annotated screenshot of the public DPS page if it helps.
   Confidence and how we know it.
3. **Action:** what to change, who owns it (DPS web team, Student Assignment, City of Durham,
   AI vendors), effort, and how to check it worked (the retest).
4. **Until it's fixed (for families):** what a parent can do today.

**Example: D02**

- *Diagnosis:* DPS site search looks only at the district's own pages, not school websites.
  A family searching for their school's principal, phone number or teachers finds nothing.
- *Evidence:* three searches (gov-01 DSA principal, gov-02 Riverside phone, gov-04 Lyons Farm
  teacher contact). The school's page was not in the 50 results for any of them. Google had the
  Riverside site at #1. The search panel opens with "Schools: 1 selected" (district only); the
  owner chose no filters. Confidence: high.
- *Action:* search all DPS sites by default, or add a "Results from schools" group. Owner: DPS web
  team (a search setting). Effort: low. Check: rerun the three searches; the school page should be
  in the top 3.
- *Until it's fixed:* search Google with the school's name, or open the school's own site from
  the DPS Schools directory.

Data changes: records.yaml/recommendations.yaml gain `plain_diagnosis`, `why_it_matters`,
`families_now`, and an optional `screenshot` (cropped to the page, no browser chrome). Fix ranking
uses severity, confidence, owner and effort, not only question count (Codex review point 1).
Third-party and AI-vendor problems are shown separately from DPS-owned fixes.

## 6. Owner decisions (2026-12-30)

1. Spanish summary: not at launch. Possible later addition. The site says it is English-only for now.
2. AI tool comparison table: keep, small, in "How we checked" only.
3. Home page opens with two examples: teacher workdays (cal-05: the right page was found, the
   year-round dates were still left out) and school assignment (D10: the answer lives only in the
   City map; AI named a wrong school 24 of 86 times).
4. Screenshots: yes, selectively, cropped to the page.

**Tone: don't beat up on DPS.**
- Lead each fix with what already works (the information is usually there and correct; Google ranks
  DPS's own page in the top 3 for 26 of 32 questions (21 before the Google address-matching fix); school-contact questions were 21 of 21 right).
- Call them "changes that would help", with effort shown; most are settings or titles.
- Keep AI mistakes made with good information (D09, D12, D13, D15) clearly separate from DPS's part.
- Screenshots only where words can't show it (the search panel's Schools filter); no "gotcha" crops.
- No factual review or approval from DPS (owner, 2026-12-30): this is an independent data exploration. She may show it to DPS contacts.

## 7. Visual design: match the polish of the owner's other sites (2026-12-30)

Reference sites: ~/Code/OscarData (Awards Patterns, Quarto, assets/site.css) and
~/Code/nowaslupiaproject (index.html). Both share the juliakm.com look. Screenshots compared
2026-12-30: the current DPS site reads as a generic dark dashboard (system font, blue links,
grey boxes, everything the same weight). The reference sites read as edited, quiet and warm.

Adopt the family system (not a copy):
- **Type:** Newsreader for text and headings (1.15rem/1.6), Courier Prime for small details
  (dates, counts, "checked on"), system sans only for small uppercase labels and nav. Fonts and
  OFL licenses from ~/Code/OscarData/assets/fonts.
- **Color tokens:** light `--bg #f7f4ee`, `--text #221e1a`, `--muted #665d52`, `--rule #d9d0c3`,
  `--accent #87642a`, `--card #fdf9ef`, `--brass #a8843f`; dark `--bg #141210`, `--text #e9e4dc`,
  `--muted #a99f92`, `--accent #c9a45c`. Light/dark toggle as on Nowa Slupia (moon/sun button,
  saved choice, defaults to the system setting).
- **Layout:** one centered reading column (~46rem), generous space, a thin rule and a small
  uppercase gold label for each section (h2), serif h3s. No grey dashboard boxes.
- **Cards:** index cards (`--card`, 1px rule, 4px brass top border, 3px radius) with +/− expanders,
  as Oscar's "Start with these six". Fix cards (Diagnosis / Evidence / Action) use this.
- **Masthead:** a themed strip like Oscar's film strip, with the site name in a label holder.
  Options for the owner: public-domain photos of Durham schools (State Archives of NC / Library
  of Congress, credited on the About page), a school-supply motif (ruled notebook paper), or no
  image (Nowa Slupia style: plain nav bar). Avoid anything that looks like grading DPS.
- **Data marks:** keep the validated blue (right) / grey (partly) / red (wrong); they pass on both
  warm surfaces (validator, 2026-12-30: light #2370cd/#ec4647 on #f7f4ee, dark #338ced/#eb6263 on
  #141210). Consider warmer, quieter steps if they clash; re-run the validator if changed.
  Labels and counts in text inks, Courier Prime for numbers.
- **Copy voice:** Oscar-style: each item is a question as a link, with a one-line plain answer
  under it ("Mostly right, but every chatbot left out the year-round dates.").
