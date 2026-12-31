"""Ask Claude each test question with web search on, and save every answer.

Usage:
  uv run python -m runners.anthropic_runner --practice            # practice questions only
  uv run python -m runners.anthropic_runner --only cal-01 --repeats 1
  uv run python -m runners.anthropic_runner                       # full run (needs frozen specs)

The prompt is sent verbatim with no system prompt. Each execution is a fresh conversation.
Raw responses are saved under runs/<run>/anthropic/ (git-ignored).
"""

from __future__ import annotations

import sys

import anthropic

from runners.common import Budget, Case, Result, load_env, parse_args, run

MODEL = "claude-haiku-5-5"
MAX_TOKENS = 16000
MAX_RESUMES = 5
# Haiku 5.5 list prices (USD per 1M tokens, prompts up to 100K) and web search fee.
PRICE = {"input": 0.10, "output": 0.50, "cache_write": 0.125, "cache_read": 0.01, "search": 0.01}
# Basic web search, not the newer dynamic-filtering variant (web_search_20260318): in a
# 2026-12-29 practice test the dynamic variant routed results through code execution and
# returned no citations, so we couldn't see which pages answers relied on. The basic variant
# returns web_search_result_location citations with URLs and cited text.
TOOLS = [{
    "type": "web_search_20250305",
    "name": "web_search",
    "max_uses": 10,  # safety ceiling per answer; recorded in the manifest
    "user_location": {"type": "approximate", "city": "Durham", "region": "North Carolina",
                      "country": "US", "timezone": "America/New_York"},
}]


def cost_of(usage) -> tuple[float, int]:
    searches = getattr(getattr(usage, "server_tool_use", None), "web_search_requests", 0) or 0
    cost = (
        usage.input_tokens * PRICE["input"]
        + usage.output_tokens * PRICE["output"]
        + (usage.cache_creation_input_tokens or 0) * PRICE["cache_write"]
        + (usage.cache_read_input_tokens or 0) * PRICE["cache_read"]
    ) / 1_000_000 + searches * PRICE["search"]
    return cost, searches


def summarize(responses: list) -> dict:
    """Pull out what scoring needs: final text, citations, queries, and result URLs."""
    text_parts, citations, queries, result_urls = [], [], [], []
    for r in responses:
        for block in r.content:
            if block.type == "text":
                text_parts.append(block.text)
                for c in getattr(block, "citations", None) or []:
                    url = getattr(c, "url", None)
                    if url:
                        citations.append({"url": url, "title": getattr(c, "title", None),
                                          "cited_text": getattr(c, "cited_text", None)})
            elif block.type == "server_tool_use" and block.name == "web_search":
                inp = block.input or {}
                queries.append(inp.get("query") or (inp.get("params") or {}).get("query"))
            elif block.type == "web_search_tool_result":
                if isinstance(block.content, list):
                    result_urls += [x.url for x in block.content if getattr(x, "url", None)]
                else:
                    queries.append(f"[search error: {block.content.error_code}]")
    last = responses[-1]
    return {
        "answer_text": "".join(text_parts).strip(),
        "cited_urls": list(dict.fromkeys(c["url"] for c in citations)),
        "citations": citations,
        "search_queries": queries,
        "result_urls": list(dict.fromkeys(result_urls)),
        "stop_reason": last.stop_reason,
        "model": last.model,
    }


def ask(client: anthropic.Anthropic, case: Case) -> tuple[list, float, int]:
    messages = [{"role": "user", "content": case.prompt}]
    responses, cost, searches, container = [], 0.0, 0, None
    for _ in range(MAX_RESUMES + 1):
        kwargs = {"container": container} if container else {}
        r = client.messages.create(model=MODEL, max_tokens=MAX_TOKENS, tools=TOOLS,
                                   messages=messages, **kwargs)
        responses.append(r)
        c, s = cost_of(r.usage)
        cost, searches = cost + c, searches + s
        container = getattr(getattr(r, "container", None), "id", None) or container
        if r.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": r.content})
    return responses, cost, searches


def main() -> int:
    args = parse_args("Ask Claude each test question with web search on.")
    load_env()
    client = anthropic.Anthropic()

    def ask_case(case: Case) -> Result:
        try:
            responses, cost, searches = ask(client, case)
        except anthropic.APIStatusError as e:
            return Result(0.0, 0, None, [], error={"status": e.status_code, "message": e.message,
                                                     "request_id": getattr(e, "request_id", None)})
        except anthropic.APIConnectionError as e:
            return Result(0.0, 0, None, [], error={"status": None, "message": f"connection error: {e}"})
        return Result(cost, searches, summarize(responses), [r.to_dict() for r in responses],
                      [r._request_id for r in responses])

    config = {
        "system": "claude", "model": MODEL, "sdk": anthropic.__version__, "tools": TOOLS,
        "max_tokens": MAX_TOKENS, "system_prompt": None,
        "thinking": "model default (adaptive)", "effort": "model default",
    }
    return run("anthropic", args, config, ask_case, Budget.from_env("anthropic"))


if __name__ == "__main__":
    sys.exit(main())
