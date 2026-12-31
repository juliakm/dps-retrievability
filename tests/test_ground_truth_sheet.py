"""Spreadsheet round trip, run against temporary copies of the specs."""

from __future__ import annotations

import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest
import yaml
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import ground_truth_sheet as gts  # noqa: E402


@pytest.fixture
def sheet(tmp_path, monkeypatch):
    gt = tmp_path / "ground_truth"
    gt.mkdir()
    for p in (ROOT / "data" / "ground_truth").glob("*.yaml"):
        spec = yaml.safe_load(p.read_text())
        if spec.get("status") == "frozen":  # tests edit the copies, so thaw them
            spec["status"] = spec.pop("frozen_from", "drafted")
            spec.pop("frozen_on", None)
        (gt / p.name).write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    monkeypatch.setattr(gts, "GT", gt)
    monkeypatch.setattr(gts, "SHEET", gt / "ground_truth.xlsx")
    gts.make(force=False)
    return gt


def _row(ws, rid):
    headers = [c.value for c in ws[1]]
    row = next(r for r in ws.iter_rows(min_row=2) if r[0].value == rid)
    return {h: row[i] for i, h in enumerate(headers)}


def _spec(gt, sid):
    return yaml.safe_load((gt / f"{sid}.yaml").read_text())


def test_answers_addresses_and_cant_verify(sheet):
    wb = load_workbook(gts.SHEET)
    r = _row(wb["Questions"], "cal-07")
    r["ANSWER (one fact per line)"].value = "No school Jan 18, 2027; student holiday\nMLK Day"
    r["Page where you found it (one per line)"].value = "https://www.dpsnc.net/page/2026-2027-district-calendars/"
    r["Checked on"].value = datetime(2026, 12, 30)
    r = _row(wb["Questions"], "enr-05")
    r["Status"].value = "Can't Verify "
    r["Notes / problems found"].value = "2027-28 date not posted"
    a = _row(wb["Addresses"], "durham-central-park")
    a["ELEMENTARY school"].value = "Example Elementary"
    a["MIDDLE school"].value = "Example Middle"
    a["Checked on"].value = "12/30/2026"
    wb.save(gts.SHEET)

    assert gts.import_sheet() == 0
    s = _spec(sheet, "cal-07")
    assert s["required_facts"] == ["No school Jan 18, 2027; student holiday", "MLK Day"]  # no ; split
    assert s["status"] == "drafted" and s["checked_on"] == "2026-12-30"
    assert s["disqualifying_errors"] == _spec(ROOT / "data" / "ground_truth", "cal-07")["disqualifying_errors"]
    s = _spec(sheet, "enr-05")
    assert s["status"] == "unverifiable" and s["notes"] == "2027-28 date not posted"
    assert _spec(sheet, "addr-01-durham-central-park-elementary")["assigned_school"] == "Example Elementary School"
    assert _spec(sheet, "addr-01-durham-central-park-high")["assigned_school"] == _spec(ROOT / "data" / "ground_truth", "addr-01-durham-central-park-high")["assigned_school"]
    real = ROOT / "data" / "ground_truth"
    assert _spec(sheet, "cal-01")["required_facts"] == _spec(real, "cal-01")["required_facts"]  # untouched row
    assert list((sheet / ".backup").iterdir())


def test_frozen_specs_and_bad_rows_block_the_whole_import(sheet):
    spec = _spec(sheet, "cal-07")
    spec["status"] = "frozen"
    (sheet / "cal-07.yaml").write_text(yaml.safe_dump(spec, sort_keys=False))
    wb = load_workbook(gts.SHEET)
    _row(wb["Questions"], "cal-07")["ANSWER (one fact per line)"].value = "changed"
    _row(wb["Questions"], "cal-04")["ANSWER (one fact per line)"].value = "fine"
    _row(wb["Questions"], "cal-05")["Status"].value = "done?"
    _row(wb["Questions"], "cal-06")["Question"].value = "edited question"
    wb.save(gts.SHEET)

    changes, errors, _ = gts.plan_import(load_workbook(gts.SHEET))
    text = "\n".join(errors)
    assert "cal-07 is frozen" in text and "unknown Status" in text and "doesn't match" in text
    assert gts.import_sheet() == 1
    # nothing written when any error exists
    assert _spec(sheet, "cal-04")["required_facts"] == _spec(ROOT / "data" / "ground_truth", "cal-04")["required_facts"]


def test_source_cells_with_words_and_several_links(sheet):
    wb = load_workbook(gts.SHEET)
    row = _row(wb["Questions"], "gov-05")
    row["ANSWER (one fact per line)"].value = "Board members page"
    row["Page where you found it (one per line)"].value = (
        "https://example.org/a/ and https://example.org/b/. (attached PDF)")
    wb.save(gts.SHEET)
    assert gts.import_sheet() == 0
    s = _spec(sheet, "gov-05")
    assert [x["url"] for x in s["sources"]] == ["https://example.org/a/", "https://example.org/b/"]
    assert "attached PDF" in s["how_found"]


def test_visible_link_text_wins_over_stale_hyperlink(sheet):
    wb = load_workbook(gts.SHEET)
    a = _row(wb["Addresses"], "twin-lakes-park")
    a["ELEMENTARY school"].value = "Oak Grove"
    a["Locator page used"].value = "https://example.org/locator?addr=-2"
    a["Locator page used"].hyperlink = "https://example.org/locator?addr=-1"
    wb.save(gts.SHEET)
    assert gts.import_sheet() == 0
    s = _spec(sheet, "addr-01-twin-lakes-park-elementary")
    assert s["locator_url"] == "https://example.org/locator?addr=-2"
    assert [x["url"] for x in s["sources"]] == ["https://example.org/locator?addr=-2"]


def test_freeze_then_reimport_unchanged_sheet_is_clean(sheet):
    for path in sheet.glob("*.yaml"):
        spec = yaml.safe_load(path.read_text())
        if spec["status"] == "todo":
            spec["status"] = "drafted"
            path.write_text(yaml.safe_dump(spec, sort_keys=False))
    assert gts.freeze("Tester", "2026-12-30") == 0
    assert _spec(sheet, "cal-01")["status"] == "frozen"
    changes, errors, _ = gts.plan_import(load_workbook(gts.SHEET))
    assert errors == [] and changes == {}
