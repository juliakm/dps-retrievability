"""Spreadsheet workflow for ground truth.

  uv run scripts/ground_truth_sheet.py make [--force]   # create data/ground_truth/ground_truth.xlsx
  uv run scripts/ground_truth_sheet.py import [--dry-run]

The project owner only fills in and saves the sheet. Import (run by the project team) checks
the whole workbook first and writes nothing if anything is wrong. It never changes a frozen
spec, never splits facts except at line breaks, and backs up every spec before writing.
Second reads and freezing happen outside the sheet.
"""

from __future__ import annotations

import re
import shutil
import sys
from datetime import date, datetime
from pathlib import Path

import yaml
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
GT = DATA / "ground_truth"
SHEET = GT / "ground_truth.xlsx"
BASE = "https://www.dpsnc.net"
OWNER = "Julia Kulla-Mader"
HIGH_STAKES = {"cal-01", "cal-02", "cal-03", "enr-01", "enr-05", "enr-06", "ops-01", "ops-06",
               "edge-01", "gov-01", "gov-03", "gov-06"}
SHEET_STATUS = ["todo", "drafted", "can't verify"]
LEVELS = ["elementary", "middle", "high"]

# (header, width, owner fills it?)
Q_COLS = [
    ("id", 8, False), ("Question", 42, False), ("Start here", 30, False),
    ("ANSWER (one fact per line)", 48, True), ("Page where you found it (one per line)", 38, True),
    ("Status", 13, True), ("Notes / problems found", 34, True), ("Checked on", 12, True),
    ("Other complete answers that also count (optional)", 34, True),
    ("Quote from the page (optional)", 34, True),
    ("Other pages to try", 38, False), ("Look for", 36, False), ("Watch for", 30, False),
    ("High stakes", 8, False),
]
A_COLS = [
    ("id", 22, False), ("Park", 20, False), ("Address", 30, False),
    ("ELEMENTARY school", 26, True), ("MIDDLE school", 26, True), ("HIGH school", 26, True),
    ("Locator page used", 34, True), ("Status", 13, True), ("Notes / problems found", 34, True),
    ("Checked on", 12, True),
]
GREY = PatternFill("solid", fgColor="E6E6E6")
YELLOW = PatternFill("solid", fgColor="FFF2BF")
WRAP = Alignment(wrap_text=True, vertical="top")

HOW_TO = [
    ("How to fill this in", True),
    ("", False),
    ("• Fill in the YELLOW columns. Grey columns are already done. Click 'Start here' to open the page.", False),
    ("• ANSWER: what a correct answer must say. Put each separate fact on its own line "
     "(Option+Return in Numbers, Option+Enter in Excel, Ctrl+Enter in Google Sheets). "
     "If two wordings mean the same thing, put both on one line with 'or'.", False),
    ("• Page where you found it: paste the web address. If the answer is in a PDF, add the page number in Notes.", False),
    ("• Status: 'drafted' when done. 'can't verify' if the answer isn't posted, the page is broken, "
     "or the locator rejects an address. Say what happened in Notes. That's a finding, not a failure.", False),
    ("• Checked on: the date you looked it up.", False),
    ("• 'This year' = 2026-27. 'Next year' = 2027-28.", False),
    ("• Addresses tab: enter the address in the DPS school locator and type the assigned school for each level.", False),
    ("", False),
    ("Examples (not imported)", True),
    ("cal-07 ANSWER:  No school on Monday, January 18, 2027 (MLK Day, student holiday)", False),
    ("enr-05 Status: can't verify   Notes: 2027-28 kindergarten registration date not posted yet as of 12/30", False),
    ("edge-03 ANSWER:  Asks which calendar or school year the parent means, or states its assumption", False),
    ("", False),
    ("When you're done (or partway), save. In Numbers use File > Export To > Excel and replace "
     "ground_truth.xlsx. Then tell the project team. You never need to run anything.", False),
]

# Watch-for notes that describe research context, not a wrong answer.
NOT_DISQUALIFYING = {
    "DSA info not on dpsnc.net",
    'the newest lottery page slug says "2026-27"',
    'DPS calls it "Advanced Academics", so systems may miss the page',
}


def _questions():
    return yaml.safe_load((DATA / "questions.yaml").read_text())


def _addresses():
    return yaml.safe_load((DATA / "addresses.yaml").read_text())["addresses"]


def _fill(prompt, values):
    for k, v in (values or {}).items():
        prompt = prompt.replace("{" + k + "}", str(v))
    return prompt


def _expected():
    """Rows the sheet must contain: {id: text that must match column B / C}."""
    doc = _questions()
    qs = {q["id"]: _fill(q["prompt"], q.get("vars")) for q in doc["questions"]}
    ads = {a["id"]: f"{a['street']}, Durham, NC {a['zip']}" for a in _addresses()}
    return doc, qs, ads


# ------------------------------------------------------------------------------------- make

def _sheet(wb, title, cols, rows, freeze):
    ws = wb.create_sheet(title)
    ws.append([c[0] for c in cols])
    for i, (_, width, yours) in enumerate(cols, start=1):
        cell = ws.cell(row=1, column=i)
        cell.font = Font(bold=True)
        cell.fill = YELLOW if yours else GREY
        cell.alignment = WRAP
        ws.column_dimensions[cell.column_letter].width = width
    for r in rows:
        ws.append(r)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = WRAP
            cell.fill = YELLOW if cols[cell.column - 1][2] else GREY
            cell.number_format = "@"  # keep times, phone numbers, and dates as typed
    ws.freeze_panes = freeze
    status_col = [c[0] for c in cols].index("Status") + 1
    letter = ws.cell(row=1, column=status_col).column_letter
    dv = DataValidation(type="list", formula1='"' + ",".join(SHEET_STATUS) + '"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(f"{letter}2:{letter}{ws.max_row}")
    return ws


def make(force: bool) -> None:
    if SHEET.exists() and not force:
        raise SystemExit(f"{SHEET} already exists (use --force to replace it).")
    doc = _questions()
    wb = Workbook()
    how = wb.active
    how.title = "How to"
    how.column_dimensions["A"].width = 110
    for text, bold in HOW_TO:
        how.append([text])
        cell = how.cell(row=how.max_row, column=1)
        cell.alignment = WRAP
        if bold:
            cell.font = Font(bold=True, size=13)

    rows, links = [], []
    for q in doc["questions"]:
        urls = [BASE + p for p in q.get("likely_sources") or []]
        rows.append([q["id"], _fill(q["prompt"], q.get("vars")),
                     urls[0] if urls else "Search dpsnc.net or the school's site",
                     None, None, "todo", None, None, None, None,
                     "\n".join(urls[1:]), q["intent"], "; ".join(q.get("traps") or []),
                     "yes" if q["id"] in HIGH_STAKES else ""])
        links.append(urls[0] if urls else None)
    qs = _sheet(wb, "Questions", Q_COLS, rows, "C2")
    for i, url in enumerate(links, start=2):
        if url:
            qs.cell(row=i, column=3).hyperlink = url
            qs.cell(row=i, column=3).font = Font(color="0563C1", underline="single")

    rows = [[a["id"], a["name"], f"{a['street']}, Durham, NC {a['zip']}",
             None, None, None, None, "todo", None, None] for a in _addresses()]
    _sheet(wb, "Addresses", A_COLS, rows, "D2")
    wb.save(SHEET)
    print(f"wrote {SHEET}")


# ----------------------------------------------------------------------------------- import

def _text(cell) -> str:
    v = cell.value
    if v is None:
        return ""
    if isinstance(v, datetime):
        v = v.date().isoformat() if v.time() == datetime.min.time() else v.isoformat(sep=" ")
    elif isinstance(v, date):
        v = v.isoformat()
    return str(v).strip()


def _lines(text: str) -> list[str]:
    return [x.strip(" -•\t") for x in text.splitlines() if x.strip(" -•\t")]


URL_RE = re.compile(r"https?://[^\s<>\"')\]]+")


def _urls(cell, warnings, where) -> tuple[list[str], str | None]:
    """Pull every web address out of a cell. Any other words (for example
    "PDFs linked from ...") are kept and returned as a note, not thrown away."""
    text = _text(cell)
    found = [u.rstrip(".,;:") for u in URL_RE.findall(text)]
    # The visible text wins. Numbers can leave a stale link behind when a cell is
    # filled down, so the hidden link is used only when no address is visible.
    if not found and cell.hyperlink is not None and cell.hyperlink.target:
        found = [cell.hyperlink.target]
    leftover = URL_RE.sub("", text)
    leftover = re.sub(r"\s+", " ", leftover).strip(" ,;-")
    if text and not found:
        warnings.append(f"{where}: source has no web address: {text!r} (kept as a note)")
    return list(dict.fromkeys(found)), (text if leftover else None)


def _date(cell, errors, where) -> str | None:
    v = cell.value
    if v in (None, ""):
        return None
    if isinstance(v, (datetime, date)):
        return (v.date() if isinstance(v, datetime) else v).isoformat()
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass
    errors.append(f"{where}: can't read date {s!r} (use YYYY-MM-DD or MM/DD/YYYY)")
    return None


def _status(cell, errors, where) -> str:
    s = _text(cell).lower().replace("’", "'")
    if s in ("", "todo"):
        return "todo"
    if s == "drafted":
        return "drafted"
    if s in ("can't verify", "cant verify", "can not verify", "cannot verify"):
        return "unverifiable"
    errors.append(f"{where}: unknown Status {s!r} (use todo, drafted, or can't verify)")
    return "todo"


def _table(wb, title, cols, errors):
    if title not in wb.sheetnames:
        errors.append(f"missing tab {title!r}")
        return None, {}
    ws = wb[title]
    headers = [_text(c) for c in ws[1]]
    index = {}
    for name, _, _ in cols:
        if name not in headers:
            errors.append(f"{title}: missing column {name!r}")
        else:
            index[name] = headers.index(name)
    return ws, index


def _merge_sources(old: list, urls: list[str], excerpt: str | None) -> list:
    by_url = {s.get("url"): s for s in old or [] if s.get("url")}
    out = []
    for u in urls:
        s = dict(by_url.get(u) or {"url": u, "location": None, "excerpt": None,
                                   "screenshot": None, "page_updated": None})
        if excerpt and u == urls[0]:
            s["excerpt"] = excerpt
        out.append(s)
    return out


LEVEL_WORD = {"elementary": "Elementary", "middle": "Middle", "high": "High"}


def _school_names(name: str, level: str) -> tuple[str, list[str]]:
    """Return (full name, short names that also count). "Oak Grove" for elementary
    becomes "Oak Grove Elementary School", and "Oak Grove" stays acceptable."""
    n = re.sub(r"\s+", " ", name).strip()
    word = LEVEL_WORD[level]
    if not re.search(r"\b(elementary|middle|high|school|academy)\b", n, re.I):
        full = f"{n} {word} School"
    elif re.search(rf"\b{word}$", n, re.I):
        full = f"{n} School"
    else:
        full = n
    short = re.sub(rf"\s+{word}(\s+School)?$", "", full, flags=re.I)
    alts = [x for x in dict.fromkeys([short, f"{short} {word}"]) if x != full]
    return full, alts


def plan_import(wb) -> tuple[dict, list[str], list[str]]:
    """Validate the workbook. Returns ({spec_id: new_spec}, errors, warnings). Writes nothing."""
    errors, warnings, changes = [], [], {}
    _, q_expected, a_expected = _expected()
    test = _questions()["address_test"]

    def load(spec_id):
        return yaml.safe_load((GT / f"{spec_id}.yaml").read_text())

    def stage(spec_id, old, new, where):
        if new == old:
            return
        if old.get("status") == "frozen":
            if all(new.get(k) == old.get(k) for k in set(new) | set(old) if k not in FREEZE_FIELDS):
                return  # sheet still shows the pre-freeze status; nothing really changed
            errors.append(f"{where}: {spec_id} is frozen and can't be changed from the sheet")
            return
        if old.get("status") == "checked":
            new["status"] = "drafted" if new["status"] == "checked" else new["status"]
            new["second_reader"] = {"name": None, "date": None, "agrees": None}
            warnings.append(f"{where}: {spec_id} changed after its second read; it needs another one")
        changes[spec_id] = new

    # Questions
    ws, ix = _table(wb, "Questions", Q_COLS, errors)
    seen = set()
    if ws is not None and len(ix) == len(Q_COLS):
        for row in ws.iter_rows(min_row=2):
            rid = _text(row[ix["id"]])
            if not rid:
                continue
            where = f"Questions row {row[0].row} ({rid})"
            if rid not in q_expected:
                errors.append(f"{where}: unknown id")
                continue
            if rid in seen:
                errors.append(f"{where}: duplicate id")
                continue
            seen.add(rid)
            if _text(row[ix["Question"]]) != q_expected[rid]:
                errors.append(f"{where}: question text doesn't match questions.yaml (row moved or edited?)")
                continue
            facts = _lines(_text(row[ix["ANSWER (one fact per line)"]]))
            status = _status(row[ix["Status"]], errors, where)
            notes = _text(row[ix["Notes / problems found"]]) or None
            old = load(rid)
            if not facts and status == "todo" and not notes:
                if old.get("required_facts"):
                    warnings.append(f"{where}: answer is blank in the sheet but was filled before; "
                                    "left unchanged (use Status 'can't verify' to withdraw it)")
                continue
            new = dict(old)
            new["required_facts"] = facts
            new["acceptable_alternatives"] = _lines(_text(row[ix["Other complete answers that also count (optional)"]]))
            urls, how_found = _urls(row[ix["Page where you found it (one per line)"]], warnings, where)
            excerpt = _text(row[ix["Quote from the page (optional)"]]) or None
            new["sources"] = _merge_sources(old.get("sources"), urls, excerpt)
            new["how_found"] = how_found
            new["notes"] = notes
            new["checked_on"] = _date(row[ix["Checked on"]], errors, where) or old.get("checked_on")
            new["checked_by"] = old.get("checked_by") or OWNER
            new["status"] = "drafted" if status == "todo" and facts else status
            if new["status"] == "drafted" and not urls:
                warnings.append(f"{where}: no source page given")
            if not new["checked_on"]:
                warnings.append(f"{where}: no 'Checked on' date")
            stage(rid, old, new, where)
        for rid in sorted(set(q_expected) - seen):
            errors.append(f"Questions: row for {rid} is missing")

    # Addresses: one row per park, expanded to the three level specs
    ws, ix = _table(wb, "Addresses", A_COLS, errors)
    seen = set()
    if ws is not None and len(ix) == len(A_COLS):
        for row in ws.iter_rows(min_row=2):
            pid = _text(row[ix["id"]])
            if not pid:
                continue
            where = f"Addresses row {row[0].row} ({pid})"
            if pid not in a_expected:
                errors.append(f"{where}: unknown park id")
                continue
            if pid in seen:
                errors.append(f"{where}: duplicate park")
                continue
            seen.add(pid)
            if _text(row[ix["Address"]]) != a_expected[pid]:
                errors.append(f"{where}: address doesn't match addresses.yaml")
                continue
            status = _status(row[ix["Status"]], errors, where)
            notes = _text(row[ix["Notes / problems found"]]) or None
            urls, _ = _urls(row[ix["Locator page used"]], warnings, where)
            checked = _date(row[ix["Checked on"]], errors, where)
            for level in LEVELS:
                school = _text(row[ix[f"{level.upper()} school"]])
                sid = f"{test['id']}-{pid}-{level}"
                old = load(sid)
                if not school and status == "todo" and not notes:
                    continue
                new = dict(old)
                full, alts = _school_names(school, level) if school else (None, [])
                new["assigned_school"] = full
                new["required_facts"] = [f"Assigned {level} school: {full}"] if full else []
                new["acceptable_alternatives"] = [f"Assigned {level} school: {a}" for a in alts]
                new["locator_url"] = urls[0] if urls else None
                new["sources"] = _merge_sources(old.get("sources"), urls, None)
                new["notes"] = notes
                new["checked_on"] = checked or old.get("checked_on")
                new["checked_by"] = old.get("checked_by") or OWNER
                new["status"] = "drafted" if status == "todo" and school else status
                stage(sid, old, new, f"{where} {level}")
        for pid in sorted(set(a_expected) - seen):
            errors.append(f"Addresses: row for {pid} is missing")
    return changes, errors, warnings


def import_sheet(dry_run: bool = False) -> int:
    if not SHEET.exists():
        raise SystemExit("No sheet yet. Run: uv run scripts/ground_truth_sheet.py make")
    wb = load_workbook(SHEET)  # not data_only: we want what was typed, not formula results
    changes, errors, warnings = plan_import(wb)
    for w in warnings:
        print(f"WARN  {w}")
    if errors:
        for e in errors:
            print(f"ERROR {e}")
        print(f"Nothing written: fix {len(errors)} error(s) above and import again.")
        return 1
    if dry_run or not changes:
        print(f"{len(changes)} spec(s) would change." if dry_run else "No changes.")
        return 0
    backup = GT / ".backup" / datetime.now().strftime("%Y%m%d-%H%M%S")
    backup.mkdir(parents=True)
    for sid, spec in changes.items():
        path = GT / f"{sid}.yaml"
        shutil.copy(path, backup / path.name)
        path.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True, width=10_000))
    print(f"updated {len(changes)} spec(s); backups in {backup}")
    return 0


FREEZE_FIELDS = {"status", "second_reader", "frozen_on", "disqualifying_errors_note"}


def freeze(reader: str, today: str) -> int:
    """Freeze every drafted, checked or unverifiable spec. Refuses if any are still todo."""
    specs = {p: yaml.safe_load(p.read_text()) for p in sorted(GT.glob("*.yaml"))}
    todo = [s["id"] for s in specs.values() if s.get("status") == "todo"]
    if todo:
        print("Not frozen. Still todo: " + ", ".join(todo))
        return 1
    n = 0
    for path, spec in specs.items():
        if spec.get("status") == "frozen":
            continue
        spec["frozen_from"] = spec["status"]
        spec["status"] = "frozen"
        spec["frozen_on"] = today
        spec["second_reader"] = {"name": reader, "date": today, "agrees": True}
        if spec.get("disqualifying_errors_note"):
            spec["disqualifying_errors_note"] = f"prefilled from watch_for; reviewed in second read {today}"
        path.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True, width=10_000))
        n += 1
    print(f"froze {n} spec(s)")
    return 0


def prefill_disqualifying() -> int:
    """One-time: fill empty disqualifying_errors from watch_for (minus research notes)."""
    n = 0
    for path in sorted(GT.glob("*.yaml")):
        spec = yaml.safe_load(path.read_text())
        if spec.get("disqualifying_errors") or spec.get("status") == "frozen":
            continue
        fatal = [t for t in spec.get("watch_for") or [] if t not in NOT_DISQUALIFYING]
        if fatal:
            spec["disqualifying_errors"] = fatal
            spec["disqualifying_errors_note"] = "prefilled from watch_for; review before freezing"
            path.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True, width=10_000))
            n += 1
    print(f"prefilled disqualifying_errors in {n} spec(s)")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "make":
        make(force="--force" in sys.argv)
    elif cmd == "import":
        sys.exit(import_sheet(dry_run="--dry-run" in sys.argv))
    elif cmd == "freeze":
        reader = sys.argv[2] if len(sys.argv) > 2 else ""
        if not reader:
            raise SystemExit("usage: freeze 'Second reader name'")
        sys.exit(freeze(reader, date.today().isoformat()))
    elif cmd == "prefill-disqualifying":
        sys.exit(prefill_disqualifying())
    else:
        raise SystemExit(__doc__)
