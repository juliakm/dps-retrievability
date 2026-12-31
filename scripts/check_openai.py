"""Check that the OpenAI API key in .env works, and that web search runs.

Step 1 (free): list models.
Step 2 (a few cents): one tiny Responses API request with the web_search tool.
Never prints the key.

Usage: uv run scripts/check_openai.py [--skip-search] [--model MODEL]
"""

from __future__ import annotations

import sys
from pathlib import Path

import openai
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL = "gpt-6.3-astra"


def main(skip_search: bool, model: str) -> int:
    load_dotenv(ROOT / ".env")
    client = openai.OpenAI()

    try:
        ids = {m.id for m in client.models.list()}
    except openai.AuthenticationError:
        print("FAIL key rejected (401). Re-copy OPENAI_API_KEY into .env.")
        return 1
    except openai.PermissionDeniedError as e:
        print(f"FAIL key lacks permission (403): {e.message}")
        return 1
    except openai.APIConnectionError:
        print("FAIL network error reaching the OpenAI API.")
        return 1
    print(f"OK   key works; {len(ids)} models; {model} available: {model in ids}")

    if skip_search:
        return 0

    try:
        response = client.responses.create(
            model=model,
            tools=[{"type": "web_search"}],
            input="Search the web once for 'Durham Public Schools' and reply with just the district's official website domain.",
        )
    except openai.BadRequestError as e:
        print(f"FAIL request rejected: {e.message}")
        return 1
    except openai.APIStatusError as e:
        print(f"FAIL API error {e.status_code}: {e.message}")
        return 1

    searches = [item for item in response.output if item.type == "web_search_call"]
    u = response.usage
    print(f"{'OK  ' if searches else 'WARN'} web search {'ran' if searches else 'did not run'}; "
          f"status={response.status}; searches={len(searches)}")
    print(f"     tokens in/out: {u.input_tokens}/{u.output_tokens}")
    print(f"     answer: {response.output_text.strip()[:200]}")
    return 0 if searches else 1


if __name__ == "__main__":
    args = sys.argv[1:]
    model = args[args.index("--model") + 1] if "--model" in args else DEFAULT_MODEL
    sys.exit(main(skip_search="--skip-search" in args, model=model))
