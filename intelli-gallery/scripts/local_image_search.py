#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def parse_query(value: str) -> dict[str, str]:
    if "@" not in value:
        return {"text": value}
    text, source = value.rsplit("@", 1)
    if not text or not source:
        return {"text": value}
    return {"text": text, "source": source}


def search(args: argparse.Namespace) -> list[dict[str, object]]:
    endpoint = os.environ.get("INTELLI_GALLERY_ENDPOINT", "http://localhost:6123").rstrip("/")
    payload: dict[str, object] = {
        "queries": [parse_query(query) for query in args.queries],
        "top_k": args.top_k,
    }
    if args.date_from:
        payload["date_from"] = args.date_from
    if args.date_to:
        payload["date_to"] = args.date_to

    headers = {"Content-Type": "application/json"}
    api_key = os.environ.get("INTELLI_GALLERY_API_KEY", "").strip()
    if api_key:
        headers["x-api-key"] = api_key

    request = Request(
        f"{endpoint}/api/search",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urlopen(request, timeout=args.timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise SystemExit(f"search failed: HTTP {exc.code} from {endpoint}") from exc
    except URLError as exc:
        raise SystemExit(f"search failed: cannot connect to {endpoint}: {exc.reason}") from exc

    results = body.get("results", body)
    if not isinstance(results, list):
        raise SystemExit("search failed: response did not contain a result list")
    return results


def resolve_paths(results: list[dict[str, object]]) -> list[dict[str, object]]:
    root = os.environ.get("INTELLI_GALLERY_ROOT", "").strip()
    if not root:
        return results
    root_path = Path(root).expanduser()
    resolved = []
    for item in results:
        copy = dict(item)
        path = str(copy.get("path", ""))
        if path and not Path(path).is_absolute():
            copy["resolved_path"] = str(root_path / path.lstrip("/"))
        resolved.append(copy)
    return resolved


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Query a local image search HTTP service.")
    parser.add_argument("queries", nargs="+", help="Query strings. Use text@source for source-specific search.")
    parser.add_argument("-k", "--top-k", type=int, default=3, help="Maximum results per query.")
    parser.add_argument("--date-from", help="Start date or timestamp accepted by the backend.")
    parser.add_argument("--date-to", help="End date or timestamp accepted by the backend.")
    parser.add_argument("--timeout", type=float, default=30.0, help="HTTP timeout in seconds.")
    parser.add_argument("--json", action="store_true", help="Print full JSON results.")
    args = parser.parse_args(argv)

    results = resolve_paths(search(args))
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0

    for index, item in enumerate(results, start=1):
        path = item.get("resolved_path") or item.get("path") or ""
        score = item.get("score", "")
        label = item.get("text") or item.get("caption") or item.get("source") or ""
        print(f"{index}. {path} {score} {label}".rstrip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
