"""Shared pieces for every runner: test cases, freeze guard, run folders, and budgets."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RUNS = ROOT / "runs"
EASTERN = ZoneInfo("America/New_York")

# School years a run's ground truth refers to (PLAN.md section 4). Change only together with
# the ground-truth specs.
CONTEXT = {"this_school_year": "2026-27", "next_school_year": "2027-28"}


def load_env() -> None:
    load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Case:
    id: str
    question_id: str
    prompt: str
    category: str


def fill(prompt: str, values: dict | None) -> str:
    for key, value in (values or {}).items():
        prompt = prompt.replace("{" + key + "}", str(value))
    return prompt


def load_cases(practice: bool = False) -> list[Case]:
    """Every case a run sends: questions plus address-test expansions."""
    if practice:
        doc = yaml.safe_load((DATA / "practice_questions.yaml").read_text())
        return [Case(q["id"], q["id"], q["prompt"], q["category"]) for q in doc["questions"]]

    doc = yaml.safe_load((DATA / "questions.yaml").read_text())
    cases = [Case(q["id"], q["id"], fill(q["prompt"], q.get("vars")), q["category"]) for q in doc["questions"]]

    test = doc["address_test"]
    addresses = yaml.safe_load((DATA / "addresses.yaml").read_text())["addresses"]
    for a in addresses:
        for level in test["levels"]:
            cases.append(Case(
                id=f"{test['id']}-{a['id']}-{level}",
                question_id=test["id"],
                prompt=fill(test["prompt"], {"level": level, "street": a["street"], "zip": a["zip"]}),
                category="address",
            ))
    return cases


def unfrozen(cases: list[Case]) -> list[str]:
    """Case ids whose ground-truth spec is missing or not frozen."""
    bad = []
    for c in cases:
        path = DATA / "ground_truth" / f"{c.id}.yaml"
        spec = yaml.safe_load(path.read_text()) if path.exists() else None
        if not spec or spec.get("status") != "frozen":
            bad.append(c.id)
    return bad


def guard_real_run(cases: list[Case]) -> None:
    """Refuse to send real questions before their answer specs are frozen (blind testing)."""
    bad = unfrozen(cases)
    if bad:
        raise SystemExit(
            f"Refusing to run: {len(bad)} case(s) don't have a frozen answer spec yet "
            f"(e.g. {', '.join(bad[:5])}). Freeze ground truth first, or use --practice."
        )


def new_run_dir(label: str) -> Path:
    stamp = datetime.now(EASTERN).strftime("%Y-%m-%dT%H%M")
    safe = re.sub(r"[^a-z0-9-]+", "-", label.lower()).strip("-")
    path = RUNS / f"{stamp}-{safe}"
    path.mkdir(parents=True, exist_ok=False)
    return path


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class Budget:
    """Tracks estimated spend and stops the run before it passes the cap."""

    provider: str
    cap_usd: float
    spent_usd: float = 0.0
    calls: int = 0
    log: list = field(default_factory=list)

    @classmethod
    def from_env(cls, provider: str) -> "Budget":
        raw = os.environ.get(f"RUN_BUDGET_USD_{provider.upper()}") or os.environ.get("RUN_BUDGET_USD")
        if not raw:
            raise SystemExit(f"Set RUN_BUDGET_USD_{provider.upper()} in .env before running.")
        return cls(provider=provider, cap_usd=float(raw))

    def check(self) -> None:
        if self.spent_usd >= self.cap_usd:
            raise BudgetExceeded(f"{self.provider}: spent ${self.spent_usd:.2f} of ${self.cap_usd:.2f} cap")

    def add(self, cost_usd: float, case_id: str) -> None:
        self.spent_usd += cost_usd
        self.calls += 1
        self.log.append({"case": case_id, "cost_usd": round(cost_usd, 5)})


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class Result:
    """One execution, as returned by a provider's ask() function."""

    cost_usd: float
    web_searches: int
    summary: dict | None
    raw: list
    request_ids: list = field(default_factory=list)
    error: dict | None = None


def parse_args(description: str):
    import argparse

    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--practice", action="store_true", help="use data/practice_questions.yaml")
    ap.add_argument("--only", help="comma-separated case ids")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--label", default=None)
    return ap.parse_args()


def select_cases(args) -> list[Case]:
    cases = load_cases(practice=args.practice)
    if args.only:
        wanted = set(args.only.split(","))
        cases = [c for c in cases if c.id in wanted]
        if not cases:
            raise SystemExit("No matching case ids.")
    if not args.practice:
        guard_real_run(cases)
    return cases


def run(provider: str, args, config: dict, ask, budget: Budget) -> int:
    """Send every case `args.repeats` times through ask(case) -> Result and save each one."""
    import time

    cases = select_cases(args)
    label = args.label or ("practice" if args.practice else "")
    run_dir = new_run_dir(f"{label}-{provider}" if label else provider)
    manifest_path = run_dir / f"manifest-{provider}.json"
    manifest = {
        "provider": provider, **config, "repeats": args.repeats, "practice": args.practice,
        "context": CONTEXT, "started_at": now_iso(), "budget_cap_usd": budget.cap_usd,
        "cases": [c.id for c in cases],
    }
    write_json(manifest_path, manifest)

    status = "completed"
    try:
        for case in cases:
            for rep in range(1, args.repeats + 1):
                budget.check()
                started, t0 = now_iso(), time.monotonic()
                result = ask(case)
                budget.add(result.cost_usd, case.id)
                write_json(run_dir / provider / f"{case.id}__r{rep}.json", {
                    "case_id": case.id, "question_id": case.question_id, "category": case.category,
                    "repeat": rep, "prompt": case.prompt, "started_at": started,
                    "seconds": round(time.monotonic() - t0, 1),
                    "cost_usd": round(result.cost_usd, 5), "web_searches": result.web_searches,
                    "error": result.error, "summary": result.summary,
                    "request_ids": result.request_ids, "raw": result.raw,
                })
                flag = "ERR " if result.error else "ok  "
                print(f"{flag}{case.id} r{rep}  searches={result.web_searches}  "
                      f"${result.cost_usd:.4f}  (total ${budget.spent_usd:.2f}/{budget.cap_usd:g})")
    except BudgetExceeded as e:
        status = f"stopped: {e}"
        print(f"STOP {e}")
    except KeyboardInterrupt:
        status = "interrupted"
        print("STOP interrupted")
    finally:
        manifest.update({"finished_at": now_iso(), "status": status,
                         "spent_usd": round(budget.spent_usd, 4), "executions": budget.calls,
                         "costs": budget.log})
        write_json(manifest_path, manifest)
        print(f"run saved to {run_dir.relative_to(ROOT)}")
    return 0 if status == "completed" else 1
