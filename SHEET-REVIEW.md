# Ground truth spreadsheet review

I inspected 33 question rows and 24 address rows and tested the importer on temporary copies. The sheet captures straightforward facts, but the imported specs still need scoring rules and reliable evidence of review. Numbers and Google Sheets export risks below are inferred from the importer. I did not test those apps directly.

## 1. Missing information disappears on import

I entered “missing” in Notes with no answer. The importer skipped the row entirely. Clearing a previously imported answer also leaves the old answer active. This matters for unpublished dates and parks the locator rejects.

**Change** — Add a single “Can't verify” choice for both tabs. Save the notes and source, exclude the item from scoring and flag any prior answer for review. Distinguish an untouched blank from an explicit withdrawal. Report skipped and unresolved IDs.

## 2. The sheet promises a lock it doesn't enforce

A frozen row can be overwritten, including its evidence, while an earlier second-reader approval survives. A filled row stayed todo in my test, while “Checked ” silently became drafted. The importer also supplies a person's name and today's date on every import with missing metadata, even for work done weeks earlier.

**Change** — Infer draft from content. Ask the owner for the actual verification date once per batch with per-row overrides. Normalize status case and whitespace, reject unknown values, and reserve approval and freezing for a separate review step. Require evidence before approval, block frozen edits and invalidate approval on substantive changes.

## 3. The importer never sets disqualifying errors

The existing Watch for hints mix fatal mistakes with research notes. For edge-01, giving Durham School of the Arts times for Durham School of Technology should invalidate an otherwise plausible answer. A missing source on the district site is a different kind of observation.

**Change** — Have the project team prefill reviewed disqualifying_errors from selected traps, including wrong school, year or assignment type where applicable. Let the owner add an optional “Wrong even if the rest is right” note. Avoid asking them to rewrite the hints.

## 4. Alternatives don't say what they replace

A flat list cannot distinguish another name for one required fact from a complete alternative process. For edge-03, a question asking which calendar the parent means could be sufficient. For a bus stop, a verified lookup process may be the entire answer. Address specs already permit locator referrals without defining whether those earn full credit.

**Change** — Predefine the rule per question type. Use one line per required fact, put equivalent wording on that line with “or”, and reserve the optional alternatives field for complete substitute answers. Map acceptable referrals to explicit full or partial credit. Show one worked example of each in How to.

## 5. The address tab repeats eight tasks three times each

The owner must repeat locator links, dates and statuses across 24 rows. There are no address-specific instructions or visible target year on that tab. Imported locator links also bypass the standard sources list.

**Change** — Use one row per park with elementary, middle and high school columns, a shared locator link, year, date and notes. Expand to the existing three IDs during import and populate standard source metadata. Explain how to record a rejected address or a level-specific exception.

## 6. Source handling can erase or merge evidence

Fourteen Questions cells contain multiple suggested links. Pasting two URLs into the source field creates one invalid URL. Import replaces the whole sources list, dropping existing locations, screenshots and update dates. A linked page title may arrive as display text.

**Change** — Accept one URL per line, read hyperlink targets when available, validate URLs and preserve evidence by matching URL. Let the owner put a PDF page or conflicting source in Notes. Require a reviewer to resolve conflicts before freezing.

## 7. Spreadsheet conversions can change the answer

A date cell imported as “2027-01-01 00:00:00”. Newlines worked, but a semicolon also split one sentence into separate required facts. Checked on accepts arbitrary strings. Formulas without cached values can appear blank with data_only enabled.

**Change** — Format answer, school and phone fields as text. Normalize native date and time values, validate verification dates and split facts only on line breaks. Flag formulas without usable values. Test a small export from the owner's chosen app with a date, bell time, phone number, multiline answer and dropdown.

## 8. A damaged export can partially update the dataset

The importer depends on exact tab and header names, assumes the ID is first and writes files as it goes. A renamed header, duplicated ID or stale prompt can cause a crash, overwrite a row or attach a correct answer to the wrong question.

**Change** — Validate the entire workbook before writing. Match IDs against the expected roster and compare prompt or address and level. Detect duplicates, missing columns and mismatched rows. Show errors by tab and row, preview changes and stage writes with a recoverable backup.

## 9. The main task is buried across thirteen columns

The first answer cell is in G. None of the suggested source cells have embedded hyperlinks. The instructions mention grey columns, but only the reference headers are grey. Long instructions lack wrapping, and the final step asks the parent to use a terminal.

**Change** — Put Question, a clickable starting link, Answer and Source first. Group optional hints and evidence to the right, wrap instructions and add one completed sample outside the import range. End the parent's task at saving and returning the workbook. Have the project team handle import and send back only rows needing clarification.
