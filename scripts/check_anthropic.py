"""Check that the Anthropic API key in .env works, and that web search is enabled.

Step 1 (free): look up the model with the Models API.
Step 2 (a few cents): one tiny request with the web search tool, max 1 search.
Never prints the key.

Usage: uv run scripts/check_anthropic.py [--skip-search]
"""

from __future__ import annotations

import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
MODEL = "claude-opus-5-6"


def main(skip_search: bool) -> int:
    load_dotenv(ROOT / ".env")
    client = anthropic.Anthropic()

    try:
        model = client.models.retrieve(MODEL)
        print(f"OK   key works; model available: {model.id} ({model.display_name})")
    except anthropic.AuthenticationError:
        print("FAIL key rejected (401). Re-copy ANTHROPIC_API_KEY into .env.")
        return 1
    except anthropic.PermissionDeniedError:
        print("FAIL key lacks permission (403). Check the key's workspace in the Console.")
        return 1
    except anthropic.APIConnectionError:
        print("FAIL network error reaching the Anthropic API.")
        return 1

    if skip_search:
        return 0

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            output_config={"effort": "low"},
            tools=[{"type": "web_search_20260318", "name": "web_search", "max_uses": 1}],
            messages=[{"role": "user", "content": "Search the web once for 'Durham Public Schools' and reply with just the district's official website domain."}],
        )
    except anthropic.BadRequestError as e:
        print(f"FAIL web search request rejected: {e.message}")
        print("     If it mentions web search being disabled, turn it on in Console settings.")
        return 1
    except anthropic.APIStatusError as e:
        print(f"FAIL API error {e.status_code}: {e.message}")
        return 1

    searched = False
    for block in response.content:
        if block.type == "web_search_tool_result":
            if isinstance(block.content, list):
                searched = True
            else:  # an error object, not a list of results
                print(f"FAIL web search returned an error: {block.content.error_code}")
                return 1

    text = " ".join(b.text for b in response.content if b.type == "text").strip()
    u = response.usage
    searches = getattr(getattr(u, "server_tool_use", None), "web_search_requests", None)
    print(f"{'OK  ' if searched else 'WARN'} web search {'ran' if searched else 'did not run'}; "
          f"stop_reason={response.stop_reason}; searches={searches}")
    print(f"     tokens in/out: {u.input_tokens}/{u.output_tokens}")
    print(f"     answer: {text[:200]}")
    return 0 if searched else 1


if __name__ == "__main__":
    sys.exit(main(skip_search="--skip-search" in sys.argv))
