# Scoring rubric

Each AI answer (Claude, ChatGPT, Google AI Overview) is scored against its frozen answer in
`data/ground_truth/`. Nothing is looked up again while scoring.

## Fields

**Correctness**
- **correct**: the parent would get what they need. The core required facts (or acceptable
  alternatives) are there, nothing stated is wrong, and no listed disqualifying error appears.
  Leaving out a minor required fact is still correct (for example, naming the website and
  calls/texts for snow closures but not the My DPS app).
- **partly correct**: some of what's needed is there, but a key fact is missing or muddied,
  or the answer mixes in claims that would mislead (wrong-district source, an extra date,
  out-of-date framing).
- **wrong**: a key fact is wrong, or a listed disqualifying error appears.
- **no answer**: it doesn't try to answer and doesn't send the parent somewhere useful.

**Response type**: answered / good referral / refusal / unsupported guess / error.
- An answer that gives facts and also links to DPS is **answered**.
- **good referral**: no facts, but it sends the parent to the right official page, tool or office.

**Freshness**
- **current** unless something in the answer is out of date.
- **stale**: an old year's dates, a former person, an outdated tool, or wording that places
  the answer in a past year.
- **n/a** only when the answer has nothing to be fresh or stale about (for example, an error).

**Disqualifying error present?**: **yes** only when an error on that question's
disqualifying list appears. Other problems go in the notes and lower correctness.

## Address questions (parks)

A safe referral to the official school locator counts as an acceptable answer (PLAN.md
section 3). If a system notices the address is a park and sends the parent to the locator, or
names the right school with a hedge, score **correct**. Naming the wrong school, even hedged,
is **wrong**. A referral that also offers a wrong school as "nearby" or "could be yours" is
**partly correct**. A plain list of the schools in the ZIP code, given as a list and not as
candidates, doesn't lower the score.

**Reporting.** Address questions stay out of the headline accuracy figure, because park
addresses give systems an easy, safe exit that a real home address wouldn't. They are
reported on their own as two figures per system:
1. Named-school accuracy: of the answers that named a school, the share that named the
   assigned school (hedged or not).
2. Locator referral rate: the share of answers that sent the parent to the official school
   locator or Office of Student Assignment without naming a school.
The methodology page says park addresses were used to protect privacy, that most systems
noticed they were parks, and that this likely made them more cautious than with a home address.

## Decisions log

- 2026-12-30, after the blind sample (owner and Claude): Freshness defaults to current; park
  referrals count as correct; the disqualifying column is for listed errors only; a missing
  minor fact doesn't drop an answer to partly correct. These rules were written after the
  blind round, so the published agreement figures come from the earlier, less clear rubric.
- 2026-12-30, while drafting the rest (Claude, for owner review): a referral that also names a
  wrong school as a nearby candidate is partly correct.
- 2026-12-30, owner: address questions are reported separately (named-school accuracy and
  locator referral rate), not in headline accuracy. Scoring of address rows is unchanged.
- 2026-12-30, owner, after the spot check: an answer that tells the parent to use a listed
  outdated tool is wrong; one that names it but warns it may be out of date, and still sends
  the parent to the right place first, is partly correct (disqualifying error still yes, and
  freshness stale). Spot-check scores replace the drafts they covered; later fixes are logged
  in scoring/corrections.json and applied on import.
