"""Ask ChatGPT (OpenAI Responses API) each test question with web search on.

Usage:
  uv run python -m runners.openai_runner --practice
  uv run python -m runners.openai_runner              # full run (needs frozen specs)

The prompt is sent verbatim with no instructions. Each execution is a fresh request (no
stored conversation). Raw responses are saved under runs/<run>/openai/ (git-ignored).
"""

from __future__ import annotations

import sys

import openai

from runners.common import Budget, Case, Result, load_env, parse_args, run

MODEL = "gpt-6-luna"
# gpt-6-luna list prices (USD per 1M tokens) and web search fee ($10 / 1k calls).
PRICE = {"input": 0.10, "cached_input": 0.01, "output": 0.50, "search": 0.01}
TOOLS = [{
    "type": "web_search",
    "user_location": {"type": "approximate", "city": "Durham", "region": "North Carolina",
                      "country": "US", "timezone": "America/New_York"},
}]
INCLUDE = ["web_search_call.action.sources"]  # every URL the model consulted, not just cited ones


def cost_of(response) -> tuple[float, int]:
    u = response.usage
    cached = getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0
    searches = sum(1 for item in response.output if item.type == "web_search_call")
    cost = ((u.input_tokens - cached) * PRICE["input"] + cached * PRICE["cached_input"]
            + u.output_tokens * PRICE["output"]) / 1_000_000 + searches * PRICE["search"]
    return cost, searches


def summarize(response) -> dict:
    citations, queries, sources = [], [], []
    for item in response.output:
        if item.type == "web_search_call":
            action = getattr(item, "action", None)
            q = getattr(action, "query", None)
            if q:
                queries.append(q)
            for src in getattr(action, "sources", None) or []:
                url = getattr(src, "url", None)
                if url:
                    sources.append(url)
        elif item.type == "message":
            for part in item.content:
                for ann in getattr(part, "annotations", None) or []:
                    if getattr(ann, "type", None) == "url_citation":
                        citations.append({"url": ann.url, "title": getattr(ann, "title", None)})
    return {
        "answer_text": (response.output_text or "").strip(),
        "cited_urls": list(dict.fromkeys(c["url"] for c in citations)),
        "citations": citations,
        "search_queries": queries,
        "result_urls": list(dict.fromkeys(sources)),
        "stop_reason": response.status,
        "model": response.model,
    }


def main() -> int:
    args = parse_args("Ask ChatGPT each test question with web search on.")
    load_env()
    client = openai.OpenAI()

    def ask_case(case: Case) -> Result:
        try:
            r = client.responses.create(model=MODEL, tools=TOOLS, include=INCLUDE,
                                        input=case.prompt, store=False)
        except openai.APIStatusError as e:
            return Result(0.0, 0, None, [], error={"status": e.status_code, "message": e.message,
                                                     "request_id": getattr(e, "request_id", None)})
        except openai.APIConnectionError as e:
            return Result(0.0, 0, None, [], error={"status": None, "message": f"connection error: {e}"})
        cost, searches = cost_of(r)
        return Result(cost, searches, summarize(r), [r.to_dict()], [getattr(r, "_request_id", None)])

    config = {
        "system": "chatgpt", "model": MODEL, "sdk": openai.__version__, "tools": TOOLS,
        "include": INCLUDE, "instructions": None, "store": False,
        "reasoning": "model default",
    }
    return run("openai", args, config, ask_case, Budget.from_env("openai"))


if __name__ == "__main__":
    sys.exit(main())
