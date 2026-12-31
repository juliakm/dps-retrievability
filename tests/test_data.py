"""Checks on the question set, addresses, and ground-truth stub generator."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import new_ground_truth_stubs as stubs  # noqa: E402

QUESTIONS = yaml.safe_load((ROOT / "data" / "questions.yaml").read_text())
ADDRESSES = yaml.safe_load((ROOT / "data" / "addresses.yaml").read_text())["addresses"]

ANSWER_TYPES = {"fact", "process", "list", "referral", "clarification"}
DURHAM_ZIPS = {"27701", "27703", "27704", "27705", "27707", "27712", "27713"}


def test_question_ids_unique():
    ids = [q["id"] for q in QUESTIONS["questions"]]
    assert len(ids) == len(set(ids))


def test_questions_have_required_fields():
    for q in QUESTIONS["questions"]:
        for field in ("id", "category", "prompt", "intent", "answer_type", "difficulty", "time_sensitive"):
            assert field in q, f"{q.get('id')} missing {field}"
        assert q["answer_type"] in ANSWER_TYPES, q["id"]
        assert q["difficulty"] in (1, 2, 3), q["id"]


def test_prompt_variables_are_filled():
    for q in QUESTIONS["questions"]:
        filled = stubs.fill(q["prompt"], q.get("vars"))
        assert "{" not in filled, f"{q['id']} has an unfilled variable"


def test_paired_questions_point_both_ways():
    by_id = {q["id"]: q for q in QUESTIONS["questions"]}
    for q in QUESTIONS["questions"]:
        if "paired_with" in q:
            assert by_id[q["paired_with"]].get("paired_with") == q["id"]


def test_one_core_park_per_durham_zip():
    core_zips = [a["zip"] for a in ADDRESSES if a["group"] == "core"]
    assert sorted(core_zips) == sorted(DURHAM_ZIPS)


def test_stub_generator_covers_everything_and_never_overwrites(tmp_path):
    (tmp_path / "data").mkdir()
    for name in ("questions.yaml", "addresses.yaml"):
        shutil.copy(ROOT / "data" / name, tmp_path / "data" / name)

    expected = len(QUESTIONS["questions"]) + len(ADDRESSES) * len(QUESTIONS["address_test"]["levels"])
    assert stubs.main(tmp_path) == (expected, 0)

    edited = tmp_path / "data" / "ground_truth" / "cal-01.yaml"
    edited.write_text("edited by hand\n")
    assert stubs.main(tmp_path) == (0, expected)
    assert edited.read_text() == "edited by hand\n"


def test_committed_stubs_match_generator():
    """Every expected stub file exists in data/ground_truth (filled-in ones may differ)."""
    expected = set(stubs.build_specs(QUESTIONS, ADDRESSES))
    present = {p.stem for p in (ROOT / "data" / "ground_truth").glob("*.yaml")}
    assert expected <= present, f"missing stubs: {sorted(expected - present)}"
