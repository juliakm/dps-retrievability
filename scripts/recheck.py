"""Re-check every answer-key source after collection (PLAN.md section 4).

    uv run python scripts/recheck.py sheet    write scoring/work/source-recheck.xlsx
    uv run python scripts/recheck.py import   read it into data/ground_truth/recheck.json

The owner opens each page by hand (dpsnc.net blocks automated visits) and says whether it
still says what the answer key says. Any question whose source changed or can't be opened
is set aside, and the site shows the count. Address questions are checked once per park,
since one lookup shows all three assigned schools.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import yaml
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
GT = ROOT / "data" / "ground_truth"
XLSX = ROOT / "scoring" / "work" / "source-recheck.xlsx"
OUT = GT / "recheck.json"
STATUS = ["same", "changed", "can't open"]
HEAD = ["No.", "Question(s)", "What it asks", "Page(s) to open", "The answer key says",
        "Still says that?", "What changed / notes", "Key"]


def _key(url: str) -> str:
    return url.rstrip("/").replace("/o/dps/page/", "/page/").lower()


def rows() -> list[dict]:
    specs = [yaml.safe_load(p.read_text()) for p in sorted(GT.glob("*.yaml"))]
    out, parks = [], {}
    for s in specs:
        if s["id"].startswith("addr-01-"):
            park, level = s["id"].removeprefix("addr-01-").rsplit("-", 1)
            parks.setdefault(park, {"address": s["prompt"].split("My address is ")[-1], "facts": {}, "ids": []})
            parks[park]["facts"][level] = "; ".join(s["required_facts"])
            parks[park]["ids"].append(s["id"])
            continue
        urls = [x["url"] for x in s.get("sources") or []]
        if not urls:
            continue  # ops-06: no source exists to re-check
        facts = list(s.get("required_facts") or [])
        if s.get("frozen_from") == "unverifiable":
            facts = ["(No answer was published when the key was made. Check whether one is posted now.)"] + facts
        out.append({"key": s["id"], "ids": [s["id"]], "prompt": s["prompt"], "urls": urls, "facts": facts})
    out.sort(key=lambda r: (_key(r["urls"][0]), r["key"]))
    for park, p in sorted(parks.items()):
        out.append({"key": f"park:{park}", "ids": sorted(p["ids"]),
                    "prompt": f"Assigned schools for {p['address']}",
                    "urls": ["https://maps.durhamnc.gov/address/?page=schools (Schools tab; type the address)"],
                    "facts": [f"{lvl}: {p['facts'][lvl]}" for lvl in ("elementary", "middle", "high") if lvl in p["facts"]]})
    return out


def sheet() -> int:
    if XLSX.exists():
        raise SystemExit(f"{XLSX.relative_to(ROOT)} exists; it may already have your answers. Move it first.")
    rs = rows()
    wb = Workbook()
    ws = wb.active
    ws.title = "Re-check"
    ws.append(HEAD)
    prev = None
    for i, r in enumerate(rs, 1):
        same_page = prev is not None and _key(r["urls"][0]) == prev
        pages = "\n".join(r["urls"]) + ("\n(same page as the row above)" if same_page else "")
        ws.append([i, "\n".join(r["ids"]) if len(r["ids"]) < 4 else f"{len(r['ids'])} address questions",
                   r["prompt"], pages, "\n".join(f"• {f}" for f in r["facts"]), None, None, r["key"]])
        prev = _key(r["urls"][0])
    for L, w in zip("ABCDEFGH", [5, 14, 40, 55, 70, 14, 40, 10]):
        ws.column_dimensions[L].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for c in ws[1]:
        c.font = Font(bold=True)
    dv = DataValidation(type="list", formula1='"' + ",".join(STATUS) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"F2:F{len(rs) + 1}")
    for n in range(1, len(rs) + 2):
        ws[f"F{n}"].fill = PatternFill("solid", fgColor="FFF4CC")
    ws.freeze_panes = "B2"
    g = wb.create_sheet("How to check")
    for line in [
        "Open each page in your browser and compare it with 'The answer key says'.",
        "same: the page still says that. changed: it says something different now (note what). "
        "can't open: the page is gone, moved, or won't load.",
        "Rows marked '(same page as the row above)' use a page you already have open.",
        "Address rows: type the park address into the Schools tab and compare all three schools.",
        "Only the facts in the answer key matter. A new banner or layout change is still 'same'.",
    ]:
        g.append([line])
    g.column_dimensions["A"].width = 120
    XLSX.parent.mkdir(parents=True, exist_ok=True)
    wb.save(XLSX)
    print(f"wrote {len(rs)} rows -> {XLSX.relative_to(ROOT)}")
    return 0


def import_() -> int:
    by_key = {r["key"]: r for r in rows()}
    ws = load_workbook(XLSX, data_only=True)["Re-check"]
    out, problems = [], []
    for row in ws.iter_rows(min_row=2, values_only=True):
        key = row[HEAD.index("Key")]
        if not key:
            continue
        status = (str(row[HEAD.index("Still says that?")] or "").strip().lower())
        if status not in STATUS:
            problems.append(f"row {row[0]}: 'Still says that?' is {status or 'blank'}")
        r = by_key[key]
        out.append({"key": key, "questions": r["ids"], "status": status or None,
                    "note": row[HEAD.index("What changed / notes")] or "",
                    "set_aside": status in ("changed", "can't open")})
    aside = sorted({q for r in out if r["set_aside"] for q in r["questions"]})
    OUT.write_text(json.dumps({"checked_by": "Julia Kulla-Mader", "checked_on": date.today().isoformat(),
                               "not_rechecked": ["ops-06 (no source exists)"], "rows": out,
                               "set_aside": aside}, indent=2, ensure_ascii=False) + "\n")
    print(f"imported {len(out)} rows -> {OUT.relative_to(ROOT)}; {len(aside)} questions set aside")
    for p in problems:
        print("  ", p)
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1:2]
    sys.exit(sheet() if cmd == ["sheet"] else import_() if cmd == ["import"] else print(__doc__) or 1)
