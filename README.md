# DPS Retrievability Evaluation

An independent evaluation of how well AI assistants (ChatGPT, Claude), Google Search, and the
Durham Public Schools website search answer common parent questions about DPS, with
evidence-based suggestions for making DPS information easier to find.

Not affiliated with Durham Public Schools.

**Status:** Planning. See [PLAN.md](PLAN.md) for the full plan and
[PLAN-REVIEW.md](PLAN-REVIEW.md) for the independent review that shaped it.

## Layout

| Folder | Contents |
|---|---|
| `data/` | Questions, test addresses (public parks), and frozen ground-truth answer specs |
| `runners/` | API runners for ChatGPT and Claude |
| `captures/` | Manual Google and DPS site search captures |
| `scoring/` | Rubric, scoring sheets, agreement stats |
| `runs/` | Raw run data (not committed) and allowlisted exports |
| `site/` | Static results website (Astro) |
| `scripts/` | Run, export, and build scripts |

## Setup

Requires [uv](https://docs.astral.sh/uv/) (manages Python 3.12 and dependencies) and Node.js 22+.

```sh
uv sync                                   # create .venv with Python 3.12 and dependencies
cp .env.example .env                      # then add API keys
uv run pytest                             # check data files and scripts
uv run scripts/new_ground_truth_stubs.py  # create blank answer specs (never overwrites)
```
