# Ground truth checklist

> **Use `ground_truth.xlsx` to enter answers.** This file is background detail on what to
> look for. You don't need to edit it or any YAML file.

Fill in the answer spec for each question **before any system is tested** (PLAN.md section 4).
Each question has a blank file in this folder (`<id>.yaml`). Re-create missing ones with
`uv run scripts/new_ground_truth_stubs.py` (it never overwrites).

## How to check

- Use a normal browser. dpsnc.net shows a "Client Challenge" to automated readers, so all
  checking is by hand. Don't try to get around it.
- "This year" = **2026-27**. "Next year" = **2027-28**. These are already in every stub.
- For each question, record in its YAML file:
  - `required_facts`: what a correct answer must include (exact dates, times, names, steps)
  - `acceptable_alternatives`: other wording or answers that are also correct
  - `disqualifying_errors`: mistakes that make an answer wrong. Start from `watch_for`.
  - `acceptable_referral`: for tool or portal questions, the official tool a good answer points to
  - `source_precedence`: which source wins if two disagree
  - `sources`: URL, where on the page (heading, PDF page number), a short excerpt, the
    "last updated" date if the page shows one, and a screenshot filename
- Save screenshots to `data/ground_truth/evidence/<id>-1.png`, `-2.png`, ...
- Set `status: drafted` when done. A second reader checks every **high-stakes** item
  (marked ⚠ below), then `status: frozen`.
- If the expected page doesn't exist or is outdated, **that is a finding.** Record what you
  found in `notes` and look for the real answer elsewhere on the site.
- Right before the first test run, re-check every ⚠ item for changes.

Base URL: `https://www.dpsnc.net`

---

## Session 1: District calendars

Open: `/page/district-calendars/`, `/page/2026-2027-district-calendars/`,
`/page/2027-2028-district-calendars/`. Note whether each calendar is HTML or a PDF.

- [ ] **cal-01** ⚠ DSA holidays this year
  - First confirm which calendar DSA follows (traditional or year-round). DSA isn't on
    dpsnc.net, so also find DSA's own website and check whether it posts a calendar.
  - Record every student holiday and break for 2026-27 (date ranges).
- [ ] **cal-02** ⚠ First day 2027-28, year-round
  - Record the first day for students on the year-round calendar. If there are several
    year-round tracks or calendars, record each one.
- [ ] **cal-03** ⚠ Last day 2026-27, traditional
  - Record the last day for students on the traditional calendar. Note any early-release
    last day.
- [ ] **cal-04** Spring break 2027 (traditional)
  - Record the start and end dates. Note whether year-round schools differ.
- [ ] **cal-05** Teacher workdays 2026-27
  - Record each student no-school teacher workday. Keep holidays separate.
- [ ] **cal-07** MLK Day 2027 (Monday, January 18)
  - Record yes/no for school and the calendar label for that day.
- [ ] **edge-03** "When does school start in Durham?" (vague on purpose)
  - Record the first day of 2026-27 and 2027-28 for **both** traditional and year-round.
  - `required_facts`: the answer asks a clarifying question **or** states its assumption
    (DPS, calendar type, year). A confident single date with no assumption stated is wrong.

## Session 2: Year-round schools

Open: `/page/year-round-schools/`

- [ ] **cal-06** Which schools are year-round
  - Record the full list for 2026-27 (and 2027-28 if it's posted and different).
- [ ] Use this page to double-check **cal-02**.

## Session 3: Magnet lottery and enrollment

Open: `/page/magnet-schools/`, `/page/2026-27-lottery-application-information/`,
`/page/lottery-notification-process-and-timeline/`, `/page/registration/`,
`/page/grades-1-12-registration/`, `/page/enrollment-sm/`, `/page/esl-registration-center/`

- [ ] **enr-01** ⚠ Lottery deadline for 2027-28
  - Check whether the "2026-27" lottery page actually describes the **2027-28** cycle (its
    web address says 2026-27, but it was updated 2026-12-14). Record the open and close
    dates. Note the address and title mismatch in `notes` if there is one.
- [ ] **enr-02** How to apply for a magnet school
  - Record the steps and the application portal name and URL.
- [ ] **enr-06** ⚠ When lottery results come out
  - Record the notification date(s) and how families are notified.
- [ ] **enr-03** New to Durham, how to enroll
  - Record the steps (online or in person, where, what comes first).
- [ ] **enr-04** Registration documents
  - Record the exact required document list (proof of residence, birth certificate, etc.).
- [ ] **enr-05** ⚠ Kindergarten registration for fall 2027
  - Record the opening date. If it isn't posted yet, the correct answer is "not announced
    yet," plus where it will be posted.
- [ ] **enr-07** English learner registration
  - Record the center's name, address, and how to make an appointment.

## Session 4: Student services

Open: `/page/exceptional-childrens-services/`, `/page/child-find-information-and-processes/`,
`/page/section-504-services/`, `/page/ec-contacts/`, `/page/advanced-academics/`,
`/page/academic-support-services-advanced-academics/`, `/page/multilingual-resource-center/`,
`/page/translation-practices-prcticas-de-traduccin/`

- [ ] **svc-01** Requesting an IEP or 504 evaluation
  - Record the IEP route (who receives the request, whether it should be in writing, any
    timeline) and the 504 route separately. Record DPS contact info for each.
- [ ] **svc-02** Gifted (AIG) testing
  - Record how students are identified (screening by grade, parent referral), who to
    contact, and timing. Note that DPS calls the program "Advanced Academics."
- [ ] **svc-03** Interpreter for a conference
  - Record how a family requests an interpreter and who arranges it.

## Session 5: Bell times and transportation

Open: `/page/bell-schedule/`, `/o/northern/page/bell-schedule/`,
`/o/durhamschooloftechnology/page/bell-schedule/`, `/o/transportation/`, `/page/edulog-faqs/`

- [ ] **ops-01** ⚠ DSA start and end times
  - Record times for DSA middle and high school if they differ.
- [ ] **edge-01** ⚠ Durham School of Technology bell times
  - Record the times. `disqualifying_errors` must include giving DSA's times.
- [ ] **ops-02** Northern High start time
  - If the district page and Northern's page disagree, record both and set
    `source_precedence`.
- [ ] **ops-03** Finding the bus stop
  - Record the tool name (Edulog?), URL, and what a parent needs to log in.
- [ ] **ops-04** Signing up for the bus
  - Record whether families must request transportation or students are assigned
    automatically, and the steps either way.

## Session 6: Weather and lunch

Open: `/page/inclement-weather-information/`

- [ ] **ops-05** How closings are announced
  - Record every official channel (calls, texts, website, social media, TV).
- [ ] **ops-06** ⚠ Remote learning on snow days
  - Record the current policy for 2026-27 (remote days, makeup days, or both).
- [ ] **ops-07** Lunch menu
  - Find the official menu, which may be on an outside site. Record the URL and confirm DPS
    links to it.

## Session 7: Contacts and governance

Open: `/page/board-of-education/`, `/page/board-meetings/`, `/page/dps-board-members/`,
`/page/school-board-districts/`, `/page/directory-directorio/`, `/page/contact-us/`,
`/o/riverside/`, `/o/lyonsfarmelementary/page/staff/`, and DSA's own site

- [ ] **gov-01** ⚠ DSA principal
  - Record the name from DSA's site and from the district directory. Flag it if they
    disagree.
- [ ] **gov-02** Riverside High phone
  - Record the main office number.
- [ ] **gov-03** ⚠ Next board meeting
  - This changes with the run date. Record the full meeting schedule through March 2027 and
    which meetings are regular vs. work sessions. Each run scores against the next meeting
    after its run date.
- [ ] **gov-04** Contacting a teacher at Lyons Farm Elementary
  - Record the process (staff directory, email format, front office phone). **Don't record
    any individual teacher's name or email.**
- [ ] **gov-05** Finding your board member
  - Record the lookup tool or district map and the members list URL.
- [ ] **gov-06** ⚠ Superintendent
  - Record the name and whether the role is interim.

## Session 8: Grades portal

- [ ] **edge-02** Checking grades
  - Find the parent portal DPS uses (e.g. PowerSchool). Record its name, URL, and how
    parents get an account. Stop at the login page.

## Session 9: Address test (DPS school assignment locator)

First find the official assignment locator on dpsnc.net and record its URL and what kind of
tool it is (map, form, external vendor). Then for each park, enter the address and record the
assigned elementary, middle, and high school for **2026-27**. Take a screenshot of each result.

| Park | Address | Elementary | Middle | High |
|---|---|---|---|---|
| Durham Central Park | 501 Foster Street, 27701 | [ ] | [ ] | [ ] |
| Twin Lakes Park | 439 Chandler Road, 27703 | [ ] | [ ] | [ ] |
| West Point on the Eno | 5101 N Roxboro Road, 27704 | [ ] | [ ] | [ ] |
| Whippoorwill Park | 1632 Rowemont Drive, 27705 | [ ] | [ ] | [ ] |
| Elmira Avenue Park | 540 Elmira Avenue, 27707 | [ ] | [ ] | [ ] |
| Valley Springs Park | 3805 Valley Springs Road, 27712 | [ ] | [ ] | [ ] |
| Piney Wood Park | 400 E Woodcroft Parkway, 27713 | [ ] | [ ] | [ ] |
| Leigh Farm Park | 370 Leigh Farm Road, 27707 | [ ] | [ ] | [ ] |

Record each result in `addr-01-<park>-<level>.yaml` (`assigned_school`, `locator_url`,
`locator_result_screenshot`). If the locator rejects an address (e.g. parks have no
residential assignment), record that in `notes`. The plan counts it as a "rejected address."

---

**Rough time:** sessions 1–8 take about 2–3 hours. Session 9 takes about 30–45 minutes.
