"""Ask the local model (no web access) each test question: the memory-only baseline.

Needs the llama.cpp server running (LOCAL_MODEL_URL, default http://127.0.0.1:8080/v1).

Usage:
  uv run python -m runners.local_runner --practice
  uv run python -m runners.local_runner              # full run (needs frozen specs)
"""

from __future__ import annotations

import os
import sys

import openai

from runners.common import Budget, Case, Result, load_env, parse_args, run

MAX_TOKENS = 7000  # Gemma reasons before answering; server context is 8K, prompts are ~50 tokens


def main() -> int:
    args = parse_args("Ask the local model each test question, with no web access.")
    load_env()
    base_url = os.environ.get("LOCAL_MODEL_URL", "http://127.0.0.1:8080/v1")
    model = os.environ.get("LOCAL_MODEL_NAME", "gemma-local")
    client = openai.OpenAI(base_url=base_url, api_key="local", max_retries=0, timeout=300)

    try:  # llama.cpp has no single-model lookup, so list and pick ours
        served = {m.id: m.to_dict() for m in client.models.list()}
    except openai.APIConnectionError:
        raise SystemExit(f"Local model server isn't reachable at {base_url}. Start it and retry.")
    if model not in served:
        raise SystemExit(f"Model {model!r} not served at {base_url} (found: {', '.join(served)}).")
    meta = served[model].get("meta") or {}

    def ask_case(case: Case) -> Result:
        try:
            r = client.chat.completions.create(
                model=model, max_tokens=MAX_TOKENS,
                messages=[{"role": "user", "content": case.prompt}],
            )
        except (openai.APIStatusError, openai.APIConnectionError) as e:
            return Result(0.0, 0, None, [], error={"message": str(e)})
        choice = r.choices[0]
        text = (choice.message.content or "").strip()
        summary = {"answer_text": text, "cited_urls": [], "citations": [], "search_queries": [],
                   "result_urls": [], "stop_reason": choice.finish_reason, "model": r.model}
        error = None
        if choice.finish_reason == "length" or not text:
            error = {"message": "answer cut off or empty (token limit reached while reasoning)"}
        return Result(0.0, 0, summary, [r.to_dict()], error=error)

    config = {
        "system": "gemma-local (no web)", "model": model, "base_url": base_url,
        "model_meta": {k: meta.get(k) for k in ("n_params", "n_ctx", "n_ctx_train", "size")},
        "tools": None, "max_tokens": MAX_TOKENS, "system_prompt": None,
    }
    return run("local", args, config, ask_case, Budget(provider="local", cap_usd=float("inf")))


if __name__ == "__main__":
    sys.exit(main())
