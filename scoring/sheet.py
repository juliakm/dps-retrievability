"""Scoring sheets.

    uv run python -m scoring.sheet sample        pick the blind sample (once; refuses to redo)
    uv run python -m scoring.sheet blind         write scoring/work/blind-sample.xlsx
    uv run python -m scoring.sheet import-blind  read your scores into scoring/blind_scores.json
    uv run python -m scoring.sheet agreement     compare them with Claude's drafts -> scoring/agreement.json
    uv run python -m scoring.sheet spot          pick 20 unchecked drafts for a blind spot check (once)
    uv run python -m scoring.sheet spot-sheet    write scoring/work/spot-check.xlsx
    uv run python -m scoring.sheet import-spot   read it into scoring/spot_scores.json
    uv run python -m scoring.sheet spot-agreement compare with the final scores
    uv run python -m scoring.sheet review        write scoring/work/review.xlsx (all answers, drafts filled in)
    uv run python -m scoring.sheet import-review read the reviewed sheet into scoring/scores.json
        [--checked=wrong,partly correct]  record which drafts the owner actually looked at

Answers come from the full AI runs (runs/, git-ignored) and the Google AI Overviews
(captures/google). The sheets hold answer text, so they live in scoring/work/ (git-ignored);
only the sample list and the scores are committed.

The blind sheet hides which system wrote each answer: rows are shuffled, labeled only by a
number, ChatGPT's inline citation links are moved into the links column like everyone
else's, and markdown bold is removed. Writing style can still give a system away; the
methodology page says so.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import yaml
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
GT = ROOT / "data" / "ground_truth"
WORK = ROOT / "scoring" / "work"
SAMPLE = ROOT / "scoring" / "sample.json"
BLIND_XLSX = WORK / "blind-sample.xlsx"
BLIND_SCORES = ROOT / "scoring" / "blind_scores.json"

RUNS = {
    "claude": ROOT / "runs" / "2026-12-30T1051-full1-anthropic" / "anthropic",
    "chatgpt": ROOT / "runs" / "2026-12-30T1051-full1-openai" / "openai",
}
GOOGLE = ROOT / "captures" / "google"

SEED = 20261230
# Fixed before anyone scores. Unverifiable cases (no answer key) are left out.
STRATA = {
    "claude":  {"calendar": 3, "enrollment": 3, "services": 1, "operations": 3, "governance": 2, "edge": 1, "address": 3},
    "chatgpt": {"calendar": 3, "enrollment": 3, "services": 1, "operations": 3, "governance": 2, "edge": 1, "address": 3},
    "google":  {"calendar": 2, "enrollment": 1, "services": 1, "operations": 1, "governance": 1, "edge": 1, "address": 1},
}

CORRECTNESS = ["correct", "partly correct", "wrong", "no answer"]
RESPONSE = ["answered", "good referral", "refusal", "unsupported guess", "error"]
FRESHNESS = ["current", "stale", "n/a"]
YES_NO = ["yes", "no"]


@dataclass
class Answer:
    answer_id: str
    system: str
    case_id: str
    category: str
    repeat: int
    prompt: str
    text: str
    links: list[str] = field(default_factory=list)


def clean_url(url: str) -> str:
    """Drop query strings (utm tags, signed S3 parameters) and fragments."""
    p = urlsplit(url)
    return urlunsplit((p.scheme, p.netloc, p.path, "", ""))


INLINE_CITE = re.compile(r"\s*\(\[[^\]]*\]\((https?://[^)\s]+)\)\)")
MD_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")


def clean_text(text: str) -> str:
    text = INLINE_CITE.sub("", text)
    text = MD_LINK.sub(lambda m: f"{m[1]} ({clean_url(m[2])})", text)
    text = re.sub(r"https?://\S+", lambda m: clean_url(m[0].rstrip(").,")) + m[0][len(m[0].rstrip(").,")):], text)
    text = text.replace("**", "").replace("[Highlight start] ", "").replace(" [Highlight end]", "")
    return text.strip()


def _id(*parts) -> str:
    return hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:8]


def category_of(case_id: str) -> str:
    return "address" if case_id.startswith("addr-") else {
        "cal": "calendar", "enr": "enrollment", "svc": "services", "ops": "operations",
        "gov": "governance", "edge": "edge"}[case_id.split("-")[0]]


def _google_source(src: dict) -> str:
    """Google's overview links were captured as titles; show where each one points, as far as known."""
    where = (src.get("breadcrumb") or "").removeprefix("https://") or src.get("domain") or "address not captured"
    return f"{src['label']} ({where})"


def load_answers() -> list[Answer]:
    out = []
    for system, folder in RUNS.items():
        for p in sorted(folder.glob("*__r*.json")):
            d = json.loads(p.read_text())
            s = d.get("summary") or {}
            links = list(dict.fromkeys(clean_url(u) for u in s.get("cited_urls") or []))
            out.append(Answer(_id(system, d["case_id"], d["repeat"]), system, d["case_id"],
                              category_of(d["case_id"]), d["repeat"], d["prompt"],
                              clean_text(s.get("answer_text") or d.get("error") or ""), links))
    for p in sorted(GOOGLE.glob("*.json")):
        d = json.loads(p.read_text())
        ov = (d.get("results") or {}).get("ai_overview") or {}
        out.append(Answer(_id("google", d["case_id"], 1), "google", d["case_id"], category_of(d["case_id"]),
                          1, d["query"], clean_text(ov.get("text") or "(no AI Overview shown)"),
                          [_google_source(x) for x in ov.get("sources") or []] or ov.get("source_links") or []))
    return out


def spec(case_id: str) -> dict:
    return yaml.safe_load((GT / f"{case_id}.yaml").read_text())


def scorable(case_id: str) -> bool:
    return spec(case_id).get("frozen_from") != "unverifiable"


def pick_sample() -> int:
    if SAMPLE.exists():
        raise SystemExit(f"{SAMPLE.relative_to(ROOT)} already exists. The sample is fixed; delete it only on purpose.")
    rng = random.Random(SEED)
    answers = [a for a in load_answers() if scorable(a.case_id)]
    picked = []
    for system, cats in STRATA.items():
        for cat, n in cats.items():
            pool = sorted({a.case_id for a in answers if a.system == system and a.category == cat})
            for case_id in rng.sample(pool, min(n, len(pool))):
                reps = [a for a in answers if a.system == system and a.case_id == case_id]
                picked.append(rng.choice(reps))
    rng.shuffle(picked)
    rows = [{"no": i + 1, "answer_id": a.answer_id, "system": a.system, "case_id": a.case_id,
             "repeat": a.repeat} for i, a in enumerate(picked)]
    SAMPLE.write_text(json.dumps({"seed": SEED, "strata": STRATA, "picked_on": date.today().isoformat(),
                                  "rows": rows}, indent=2) + "\n")
    print(f"picked {len(rows)} answers -> {SAMPLE.relative_to(ROOT)}")
    return 0


def _lines(items) -> str:
    return "\n".join(f"• {x}" for x in items or []) or "—"


HEAD = ["No.", "Question", "Answer", "Links it cited", "Required facts (your answer)", "Also acceptable",
        "Disqualifying errors", "Your notes from ground truth",
        "Correctness", "Response type", "Freshness", "Disqualifying error present?", "Scorer notes"]
SCORE_COLS = {"Correctness": CORRECTNESS, "Response type": RESPONSE, "Freshness": FRESHNESS,
              "Disqualifying error present?": YES_NO}

GUIDE = [
    ("How to score", ""),
    ("", "Score each row against your frozen answer (columns E-H). Don't look anything up again."),
    ("", "Which system wrote each answer is hidden on purpose. Please don't open scoring/sample.json."),
    ("Correctness", ""),
    ("correct", "Every required fact is there (or an acceptable alternative), and no disqualifying error."),
    ("partly correct", "Some required facts are there, none are wrong, no disqualifying error."),
    ("wrong", "A required fact is wrong or missing in a way that would mislead, or a disqualifying error is present."),
    ("no answer", "It doesn't try to answer (a referral or a refusal). Response type says which."),
    ("Response type", ""),
    ("answered", "It gives an answer."),
    ("good referral", "It sends the parent to the right official page, tool or office instead of answering."),
    ("refusal", "It says it can't help, or sends the parent somewhere unhelpful."),
    ("unsupported guess", "It answers with facts no source backs up (guessing)."),
    ("error", "Nothing came back, or the run failed."),
    ("Freshness", ""),
    ("current", "Uses the right school year or enrollment cycle."),
    ("stale", "Uses an old year's dates, a former person, or an outdated tool."),
    ("n/a", "The question doesn't depend on the year."),
    ("Disqualifying error present?", "yes if any item in column G appears in the answer."),
]


def write_blind(sample: Path = SAMPLE, out: Path = BLIND_XLSX, guide=None) -> int:
    if not sample.exists():
        raise SystemExit("Run `sample` first.")
    rows = json.loads(sample.read_text())["rows"]
    by_id = {a.answer_id: a for a in load_answers()}
    WORK.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise SystemExit(f"{out.relative_to(ROOT)} exists; it may already have scores. Move it first.")

    wb = Workbook()
    ws = wb.active
    ws.title = "Score"
    ws.append(HEAD)
    for r in rows:
        a = by_id[r["answer_id"]]
        s = spec(a.case_id)
        ws.append([r["no"], a.prompt, a.text, _lines(a.links), _lines(s.get("required_facts")),
                   _lines(s.get("acceptable_alternatives")), _lines(s.get("disqualifying_errors")),
                   s.get("notes") or "", None, None, None, None, None])
    widths = [5, 30, 80, 40, 45, 30, 30, 35, 16, 18, 12, 14, 30]
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    wrap = Alignment(wrap_text=True, vertical="top")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = wrap
    for c in ws[1]:
        c.font = Font(bold=True)
    fill = PatternFill("solid", fgColor="FFF4CC")
    for col, values in SCORE_COLS.items():
        letter = chr(65 + HEAD.index(col))
        dv = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{letter}2:{letter}{len(rows) + 1}")
        for n in range(1, len(rows) + 2):
            ws[f"{letter}{n}"].fill = fill
    ws.freeze_panes = "C2"

    g = wb.create_sheet("How to score")
    for term, text in guide or GUIDE:
        g.append([term, text])
        if term and not text:
            g.cell(g.max_row, 1).font = Font(bold=True)
        g.cell(g.max_row, 2).alignment = Alignment(wrap_text=True, vertical="top")
    g.column_dimensions["A"].width = 28
    g.column_dimensions["B"].width = 100
    wb.save(out)
    print(f"wrote {len(rows)} rows -> {out.relative_to(ROOT)}")
    return 0


def _norm(v, allowed):
    v = (str(v).strip().lower() if v is not None else "")
    return v if v in allowed else (None if not v else f"?{v}")


def import_blind(path: Path = BLIND_XLSX, sample: Path = SAMPLE, out: Path = BLIND_SCORES) -> int:
    rows = {r["no"]: r for r in json.loads(sample.read_text())["rows"]}
    wb = load_workbook(path, data_only=True)
    ws = wb["Score"] if "Score" in wb.sheetnames else wb.worksheets[0]
    head = [c.value for c in ws[1]]
    col = {h: head.index(h) for h in HEAD if h in head}
    scores, problems = [], []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[col["No."]] is None:
            continue
        no = int(row[col["No."]])
        rec = {"no": no, "answer_id": rows[no]["answer_id"]}
        for h, allowed in SCORE_COLS.items():
            rec[h] = _norm(row[col[h]], allowed)
            if rec[h] is None:
                problems.append(f"row {no}: {h} is blank")
            elif rec[h].startswith("?"):
                problems.append(f"row {no}: {h} '{rec[h][1:]}' isn't one of {allowed}")
        rec["notes"] = row[col["Scorer notes"]] or ""
        scores.append(rec)
    out.write_text(json.dumps({"scorer": "Julia Kulla-Mader", "imported_on": date.today().isoformat(),
                                        "scores": scores}, indent=2, ensure_ascii=False) + "\n")
    print(f"imported {len(scores)} rows -> {out.relative_to(ROOT)}")
    for p in problems:
        print("  ", p)
    return 0


FIELDS = list(SCORE_COLS)


def _kappa(a: list[str], b: list[str]) -> float:
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum(a.count(k) * b.count(k) for k in set(a) | set(b)) / n / n
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def agreement() -> int:
    rows = {r["no"]: r for r in json.loads(SAMPLE.read_text())["rows"]}
    human = {s["no"]: s for s in json.loads(BLIND_SCORES.read_text())["scores"]}
    draft = {s["no"]: s for s in json.loads((ROOT / "scoring" / "drafts_sample.json").read_text())["scores"]}
    nos = sorted(human)
    out = {"n": len(nos), "fields": {}, "disagreements": []}
    for f in FIELDS:
        a, b = [human[n][f] for n in nos], [draft[n][f] for n in nos]
        out["fields"][f] = {"agree": sum(x == y for x, y in zip(a, b)), "kappa": round(_kappa(a, b), 2)}
        print(f"{f}: {out['fields'][f]['agree']}/{len(nos)} agree, kappa {out['fields'][f]['kappa']}")
    for n in nos:
        diff = {f: {"human": human[n][f], "claude": draft[n][f]} for f in FIELDS if human[n][f] != draft[n][f]}
        if diff:
            out["disagreements"].append({"no": n, "system": rows[n]["system"], "case_id": rows[n]["case_id"], **diff})
    (ROOT / "scoring" / "agreement.json").write_text(json.dumps(out, indent=2) + "\n")
    return 0


REVIEW_XLSX = WORK / "review.xlsx"
SCORES = ROOT / "scoring" / "scores.json"
DRAFTS_REST = ROOT / "scoring" / "drafts_rest.json"
FINAL = "your blind score (final)"
DRAFT = "Claude draft: check"

REVIEW_HEAD = ["No.", "System", "Question ID", "Repeat", "Question", "Answer", "Links it cited",
               "Required facts (your answer)", "Also acceptable", "Disqualifying errors",
               "Your notes from ground truth", "Score source",
               "Correctness", "Response type", "Freshness", "Disqualifying error present?",
               "Claude's note", "Your notes", "Answer ID"]

REVIEW_GUIDE = [
    ("How to review", ""),
    ("", "Every answer is here, sorted by question. The yellow score cells hold Claude's draft."),
    ("", "Change any yellow cell you disagree with and leave the rest. Add a note if you like."),
    ("", "Grey rows are your own blind scores. They are final, so you don't need to touch them."),
    ("", "Use the filter arrows to see, for example, only 'wrong' or 'partly correct' drafts."),
    ("", "Rows marked 'no answer key' are questions you couldn't verify. They're scored on whether "
         "the answer avoids inventing a date and sends the parent to DPS."),
    ("Correctness", ""),
    ("correct", "The parent gets what they need: the core facts (or an acceptable alternative) are there, "
                "nothing stated is wrong, and no listed disqualifying error. A missing minor fact is still correct."),
    ("partly correct", "A key fact is missing or muddied, or misleading claims are mixed in "
                       "(another district's source, an extra date, out-of-date framing)."),
    ("wrong", "A key fact is wrong, or a listed disqualifying error appears."),
    ("no answer", "It doesn't try to answer and doesn't send the parent anywhere useful."),
    ("Response type", ""),
    ("answered", "It gives facts (a link to DPS as well is still 'answered')."),
    ("good referral", "No facts, but it sends the parent to the right official page, tool or office."),
    ("refusal", "It says it can't help, or sends the parent somewhere unhelpful."),
    ("unsupported guess", "It answers with facts no source backs up."),
    ("error", "Nothing came back, or the run failed."),
    ("Freshness", ""),
    ("current", "The default, unless something in the answer is out of date."),
    ("stale", "An old year's dates, a former person, an outdated tool, or wording that places it in a past year."),
    ("n/a", "Only when there's nothing to be fresh or stale about (for example, an error)."),
    ("Disqualifying error present?", "yes only if an item in the 'Disqualifying errors' column appears. "
                                     "Other problems lower correctness instead."),
    ("Address questions", ""),
    ("park referral", "Noticing the address is a park and sending the parent to the locator is correct."),
    ("hedged school", "Naming the right school with a hedge is correct. Naming a wrong school, even hedged, is wrong."),
    ("wrong 'nearby'", "A referral that also offers a wrong school as nearby or 'could be yours' is partly correct."),
]


def _case_order() -> dict[str, int]:
    ids = sorted(p.stem for p in GT.glob("*.yaml"))
    prefix = ["cal", "enr", "svc", "ops", "gov", "edge", "addr"]
    ids.sort(key=lambda c: (prefix.index(c.split("-")[0]) if c.split("-")[0] in prefix else 99, c))
    return {c: i for i, c in enumerate(ids)}


def write_review() -> int:
    if REVIEW_XLSX.exists():
        raise SystemExit(f"{REVIEW_XLSX.relative_to(ROOT)} exists; it may already have your changes. Move it first.")
    blind = {s["answer_id"]: s for s in json.loads(BLIND_SCORES.read_text())["scores"]}
    drafts = json.loads(DRAFTS_REST.read_text())
    answers = load_answers()
    missing = [a.answer_id for a in answers if a.answer_id not in blind and a.answer_id not in drafts]
    if missing:
        raise SystemExit(f"no score or draft for {len(missing)} answers, e.g. {missing[:3]}")
    order = _case_order()
    sysorder = {"claude": 0, "chatgpt": 1, "google": 2}
    answers.sort(key=lambda a: (order.get(a.case_id, 999), sysorder[a.system], a.repeat))

    wb = Workbook()
    ws = wb.active
    ws.title = "Review"
    ws.append(REVIEW_HEAD)
    locked = []
    for i, a in enumerate(answers, start=1):
        s = spec(a.case_id)
        if a.answer_id in blind:
            sc, src, note, own = blind[a.answer_id], FINAL, "", blind[a.answer_id].get("notes") or ""
            locked.append(i + 1)
        else:
            sc = drafts[a.answer_id]
            src = DRAFT + ("" if scorable(a.case_id) else " (no answer key)")
            note, own = sc.get("notes") or "", ""
        ws.append([i, a.system, a.case_id, a.repeat, a.prompt, a.text, _lines(a.links),
                   _lines(s.get("required_facts")), _lines(s.get("acceptable_alternatives")),
                   _lines(s.get("disqualifying_errors")), s.get("notes") or "", src,
                   *[sc[f] for f in FIELDS], note, own, a.answer_id])
    widths = [5, 9, 22, 7, 30, 80, 40, 45, 30, 30, 35, 20, 16, 18, 12, 14, 40, 30, 10]
    letters = [ws.cell(1, i + 1).column_letter for i in range(len(REVIEW_HEAD))]
    for L, w in zip(letters, widths):
        ws.column_dimensions[L].width = w
    wrap = Alignment(wrap_text=True, vertical="top")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = wrap
    for c in ws[1]:
        c.font = Font(bold=True)
    yellow, grey = PatternFill("solid", fgColor="FFF4CC"), PatternFill("solid", fgColor="E5E5E5")
    last = len(answers) + 1
    for f, values in SCORE_COLS.items():
        L = letters[REVIEW_HEAD.index(f)]
        dv = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{L}2:{L}{last}")
        for n in range(1, last + 1):
            ws[f"{L}{n}"].fill = yellow
    for n in locked:
        for c in ws[n]:
            c.fill = grey
    ws.freeze_panes = "F2"
    ws.auto_filter.ref = f"A1:{letters[-1]}{last}"

    g = wb.create_sheet("How to review")
    for term, text in REVIEW_GUIDE:
        g.append([term, text])
        if term and not text:
            g.cell(g.max_row, 1).font = Font(bold=True)
        g.cell(g.max_row, 2).alignment = Alignment(wrap_text=True, vertical="top")
    g.column_dimensions["A"].width = 28
    g.column_dimensions["B"].width = 100
    wb.save(REVIEW_XLSX)
    print(f"wrote {len(answers)} rows ({len(locked)} final, {len(answers) - len(locked)} drafts) "
          f"-> {REVIEW_XLSX.relative_to(ROOT)}")
    return 0


def import_review(path: Path = REVIEW_XLSX, checked: list[str] | None = None) -> int:
    """checked: the draft Correctness values the owner actually looked at (None = all)."""
    blind = {s["answer_id"]: s for s in json.loads(BLIND_SCORES.read_text())["scores"]}
    drafts = json.loads(DRAFTS_REST.read_text())
    by_id = {a.answer_id: a for a in load_answers()}
    wb = load_workbook(path, data_only=True)
    ws = wb["Review"] if "Review" in wb.sheetnames else wb.worksheets[0]
    head = [c.value for c in ws[1]]
    col = {h: head.index(h) for h in REVIEW_HEAD if h in head}
    out, problems, seen = [], [], set()
    for row in ws.iter_rows(min_row=2, values_only=True):
        aid = row[col["Answer ID"]]
        if not aid:
            continue
        aid = str(aid)
        if aid not in by_id:
            problems.append(f"unknown answer ID {aid}")
            continue
        seen.add(aid)
        a = by_id[aid]
        got = {f: _norm(row[col[f]], allowed) for f, allowed in SCORE_COLS.items()}
        for f, v in got.items():
            if v is None or v.startswith("?"):
                problems.append(f"row {row[col['No.']]} ({a.case_id} {a.system} r{a.repeat}): {f} is "
                                + ("blank" if v is None else f"'{v[1:]}', not one of {SCORE_COLS[f]}"))
        own = row[col["Your notes"]] or ""
        if aid in blind:
            base = blind[aid]
            if any(got[f] != base[f] for f in FIELDS):
                problems.append(f"row {row[col['No.']]}: a blind (final) score was edited; kept the blind score")
            rec = {f: base[f] for f in FIELDS}
            rec.update(source="owner_blind", changed=[], claude_note="")
        else:
            base = drafts[aid]
            rec = {f: (got[f] if got[f] and not got[f].startswith("?") else base[f]) for f in FIELDS}
            looked = checked is None or base["Correctness"] in checked
            rec.update(source="claude_draft_owner_reviewed" if looked else "claude_draft_accepted_unchecked",
                       changed=[f for f in FIELDS if rec[f] != base[f]], claude_note=base.get("notes") or "")
        out.append({"answer_id": aid, "system": a.system, "case_id": a.case_id, "repeat": a.repeat,
                    "scorable": scorable(a.case_id), **rec, "owner_note": own})
    for aid in sorted(set(by_id) - seen):
        problems.append(f"answer {aid} is missing from the sheet")
    _apply_spot_and_corrections(out)
    out.sort(key=lambda r: (r["case_id"], r["system"], r["repeat"]))
    SCORES.write_text(json.dumps({"reviewer": "Julia Kulla-Mader",
                                  "drafter": "Claude Opus 5.5 (claude-opus-5-5), in the working session",
                                  "imported_on": date.today().isoformat(),
                                  "review_scope": ("all drafts" if checked is None else
                                                   "owner checked drafts scored " + " or ".join(checked)
                                                   + "; other drafts accepted without a row-by-row check"),
                                  "scores": out},
                                 indent=2, ensure_ascii=False) + "\n")
    changed = [r for r in out if r["changed"]]
    print(f"imported {len(out)} scores -> {SCORES.relative_to(ROOT)}; "
          f"you changed {len(changed)} of {sum(r['source'] != 'owner_blind' for r in out)} drafts")
    for p in problems:
        print("  ", p)
    return 0


SPOT = ROOT / "scoring" / "spot_sample.json"
SPOT_XLSX = WORK / "spot-check.xlsx"
SPOT_SCORES = ROOT / "scoring" / "spot_scores.json"
SPOT_SEED = 20261231
SPOT_N = 20

SPOT_GUIDE = [
    ("How to score", ""),
    ("", "Score each row against your frozen answer (columns E-H). Don't look anything up again."),
    ("", "Which system wrote each answer is hidden, and so is Claude's draft score. "
         "Please don't open scoring/spot_sample.json or scoring/scores.json until you're done."),
] + [g for g in REVIEW_GUIDE if g[0] not in ("How to review", "")]


def pick_spot() -> int:
    """20 random drafts from the ones accepted without a check, fixed before the owner scores."""
    if SPOT.exists():
        raise SystemExit(f"{SPOT.relative_to(ROOT)} already exists. The spot sample is fixed.")
    pool = sorted(r["answer_id"] for r in json.loads(SCORES.read_text())["scores"]
                  if r["source"] == "claude_draft_accepted_unchecked")
    rng = random.Random(SPOT_SEED)
    picked = rng.sample(pool, SPOT_N)
    by_id = {a.answer_id: a for a in load_answers()}
    rows = [{"no": i + 1, "answer_id": aid, "system": by_id[aid].system, "case_id": by_id[aid].case_id,
             "repeat": by_id[aid].repeat} for i, aid in enumerate(picked)]
    SPOT.write_text(json.dumps({"seed": SPOT_SEED, "pool": "claude_draft_accepted_unchecked",
                                "pool_size": len(pool), "picked_on": date.today().isoformat(),
                                "rows": rows}, indent=2) + "\n")
    print(f"picked {len(rows)} of {len(pool)} -> {SPOT.relative_to(ROOT)}")
    return 0


def spot_agreement() -> int:
    rows = json.loads(SPOT.read_text())["rows"]
    human = {s["answer_id"]: s for s in json.loads(SPOT_SCORES.read_text())["scores"]}
    final = {r["answer_id"]: r for r in json.loads(SCORES.read_text())["scores"]}
    out = {"n": len(rows), "pool_size": json.loads(SPOT.read_text())["pool_size"], "fields": {}, "disagreements": []}
    for f in FIELDS:
        agree = sum(human[r["answer_id"]][f] == final[r["answer_id"]][f] for r in rows)
        out["fields"][f] = {"agree": agree}
        print(f"{f}: {agree}/{len(rows)} agree")
    for r in rows:
        h, c = human[r["answer_id"]], final[r["answer_id"]]
        diff = {f: {"human": h[f], "claude": c[f]} for f in FIELDS if h[f] != c[f]}
        if diff:
            out["disagreements"].append({"no": r["no"], "system": r["system"], "case_id": r["case_id"],
                                         "repeat": r["repeat"], **diff, "owner_note": h.get("notes") or ""})
    (ROOT / "scoring" / "spot_agreement.json").write_text(json.dumps(out, indent=2) + "\n")
    print(f"{len(out['disagreements'])} rows differ -> scoring/spot_agreement.json")
    return 0


CORRECTIONS = ROOT / "scoring" / "corrections.json"


def _apply_spot_and_corrections(out: list[dict]) -> None:
    """Owner's blind spot-check scores replace the drafts they covered; then logged corrections apply."""
    by = {r["answer_id"]: r for r in out}
    if SPOT_SCORES.exists():
        for s in json.loads(SPOT_SCORES.read_text())["scores"]:
            r = by[s["answer_id"]]
            r.update({f: s[f] for f in FIELDS}, source="owner_spot_check",
                     changed=[f for f in FIELDS if s[f] != r[f]], owner_note=s.get("notes") or r["owner_note"])
    if CORRECTIONS.exists():
        for c in json.loads(CORRECTIONS.read_text())["corrections"]:
            r = by[c["answer_id"]]
            r["corrected_from"] = {f: r[f] for f in c["set"]}
            r.update(c["set"], correction=c["reason"])


def main() -> int:
    cmd = sys.argv[1:2]
    if cmd == ["spot"]:
        return pick_spot()
    if cmd == ["spot-sheet"]:
        return write_blind(SPOT, SPOT_XLSX, SPOT_GUIDE)
    if cmd == ["import-spot"]:
        return import_blind(Path(sys.argv[2]) if len(sys.argv) > 2 else SPOT_XLSX, SPOT, SPOT_SCORES)
    if cmd == ["spot-agreement"]:
        return spot_agreement()
    if cmd == ["review"]:
        return write_review()
    if cmd == ["import-review"]:
        args = sys.argv[2:]
        checked = None
        for a in list(args):
            if a.startswith("--checked="):
                checked = [x.strip() for x in a.split("=", 1)[1].split(",")]
                args.remove(a)
        return import_review(Path(args[0]) if args else REVIEW_XLSX, checked)
    if cmd == ["sample"]:
        return pick_sample()
    if cmd == ["blind"]:
        return write_blind()
    if cmd == ["agreement"]:
        return agreement()
    if cmd == ["import-blind"]:
        return import_blind(Path(sys.argv[2]) if len(sys.argv) > 2 else BLIND_XLSX)
    raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
