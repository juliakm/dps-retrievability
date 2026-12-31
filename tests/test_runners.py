"""Checks on shared runner code (no API calls)."""

from __future__ import annotations

import pytest
import yaml

from runners import common


def test_case_expansion_matches_stub_files():
    doc = yaml.safe_load((common.DATA / "questions.yaml").read_text())
    addresses = yaml.safe_load((common.DATA / "addresses.yaml").read_text())["addresses"]
    cases = common.load_cases()
    expected = len(doc["questions"]) + len(addresses) * len(doc["address_test"]["levels"])
    assert len(cases) == expected
    assert len({c.id for c in cases}) == len(cases)
    stubs = {p.stem for p in (common.DATA / "ground_truth").glob("*.yaml")}
    assert {c.id for c in cases} <= stubs
    assert not any("{" in c.prompt for c in cases)


def test_practice_cases_are_not_about_dps():
    for c in common.load_cases(practice=True):
        assert "Durham Public Schools" not in c.prompt and "DPS" not in c.prompt


def test_guard_blocks_unfrozen_specs(tmp_path, monkeypatch):
    cases = common.load_cases()[:1]
    (tmp_path / "ground_truth").mkdir()
    (tmp_path / "ground_truth" / f"{cases[0].id}.yaml").write_text("status: drafted\n")
    monkeypatch.setattr(common, "DATA", tmp_path)
    with pytest.raises(SystemExit, match="Refusing to run"):
        common.guard_real_run(cases)


def test_real_ground_truth_is_frozen():
    assert common.unfrozen(common.load_cases()) == []


def test_budget_stops_at_cap():
    b = common.Budget(provider="test", cap_usd=0.05)
    b.check()
    b.add(0.06, "x")
    with pytest.raises(common.BudgetExceeded):
        b.check()
