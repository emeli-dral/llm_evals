#!/usr/bin/env python3
"""Export raw trace payloads from Grafana Tempo into one portable JSON file."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def request_json(url: str, timeout: float) -> dict:
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tempo-url", default="http://localhost:3200")
    parser.add_argument("--service", default="llm-support")
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--force", action="store_true", help="Overwrite the output file.")
    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit must be positive")
    if args.output.exists() and not args.force:
        parser.error(f"output already exists: {args.output} (use --force to replace it)")

    base_url = args.tempo_url.rstrip("/")
    traceql = f'{{ resource.service.name = "{args.service}" }}'
    search_url = f"{base_url}/api/search?{urllib.parse.urlencode({'q': traceql, 'limit': args.limit})}"

    try:
        search = request_json(search_url, args.timeout)
        trace_ids = []
        seen = set()
        for item in search.get("traces", []):
            trace_id = item.get("traceID") or item.get("traceId")
            if trace_id and trace_id not in seen:
                seen.add(trace_id)
                trace_ids.append(trace_id)

        exported = []
        for index, trace_id in enumerate(trace_ids, start=1):
            url = f"{base_url}/api/traces/{urllib.parse.quote(trace_id)}"
            exported.append({"trace_id": trace_id, "trace": request_json(url, args.timeout)})
            print(f"Fetched {index}/{len(trace_ids)}: {trace_id}", file=sys.stderr)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"Tempo export failed: {exc}", file=sys.stderr)
        return 1

    bundle = {
        "format": "tempo-trace-export-v1",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "service": args.service,
        "trace_count": len(exported),
        "traces": exported,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(exported)} traces to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

