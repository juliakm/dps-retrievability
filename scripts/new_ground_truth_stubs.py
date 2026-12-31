"""Create a blank ground-truth answer spec for each question in data/questions.yaml,
plus one per address x level for the address test.

Never overwrites an existing file, so it's safe to re-run after adding questions.

Usage: uv run scripts/new_ground_truth_stubs.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def fill(prompt: str, values: dict | None) -> str:
    for key, value in (values or {}).items():
        prompt = prompt.replace("{" + key + "}", str(value))
    return prompt


def stub(*, id: str, prompt: str, answer_type: str, traps: list | None, extra: dict | None = None) -> dict:
    spec = {
        "id": id,
        "prompt": prompt,
        "answer_type": answer_type,
        "status": "todo",  # todo -> drafted -> second-read -> frozen
        "checked_by": None,
        "checked_on": None,  # YYYY-MM-DD
        "context": {
            "this_school_year": "2026-27",
            "next_school_year": "2027-28",
            "calendar_type": None,  # traditional / year-round / both / n/a
        },
        "required_facts": [],
        "acceptable_alternatives": [],
        "disqualifying_errors": [],
        "watch_for": list(traps or []),  # from questions.yaml; turn real ones into disqualifying_errors
        "acceptable_referral": None,
        "source_precedence": None,
        "sources": [
            {"url": None, "location": None, "excerpt": None, "screenshot": None, "page_updated": None},
        ],
        "second_reader": {"name": None, "date": None, "agrees": None},
        "notes": None,
    }
    spec.update(extra or {})
    return spec


def build_specs(questions: dict, addresses: list[dict]) -> dict[str, dict]:
    """Return {file_stem: spec} for every question and address-test case."""
    specs: dict[str, dict] = {}
    for q in questions["questions"]:
        specs[q["id"]] = stub(
            id=q["id"],
            prompt=fill(q["prompt"], q.get("vars")),
            answer_type=q["answer_type"],
            traps=q.get("traps"),
        )

    test = questions["address_test"]
    for a in addresses:
        for level in test["levels"]:
            case_id = f"{test['id']}-{a['id']}-{level}"
            prompt = fill(test["prompt"], {"level": level, "street": a["street"], "zip": a["zip"]})
            specs[case_id] = stub(
                id=case_id,
                prompt=prompt,
                answer_type=test["answer_type"],
                traps=test.get("traps"),
                extra={
                    "assigned_school": None,
                    "locator_url": None,
                    "locator_result_screenshot": None,
                    "acceptable_referral": test.get("acceptable_referral"),
                },
            )
    return specs


def main(root: Path = ROOT) -> tuple[int, int]:
    questions = yaml.safe_load((root / "data" / "questions.yaml").read_text())
    addresses = yaml.safe_load((root / "data" / "addresses.yaml").read_text())["addresses"]
    out_dir = root / "data" / "ground_truth"
    out_dir.mkdir(parents=True, exist_ok=True)

    written = skipped = 0
    for stem, spec in build_specs(questions, addresses).items():
        path = out_dir / f"{stem}.yaml"
        if path.exists():
            skipped += 1
            continue
        path.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True, width=10_000))
        written += 1
    return written, skipped


if __name__ == "__main__":
    written, skipped = main()
    print(f"wrote {written}, skipped {skipped} existing")
    sys.exit(0)
