#!/usr/bin/env python3
"""Normalize Tempo exports or documented JSON/JSONL traces for analysis."""

from __future__ import annotations

import argparse
import base64
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


QUESTION_KEYS = (
    "llm.question",
    "gen_ai.prompt",
    "gen_ai.input.messages",
    "input.value",
)
ANSWER_KEYS = (
    "llm.answer",
    "gen_ai.completion",
    "gen_ai.output.messages",
    "output.value",
)
MODEL_KEYS = ("llm.model", "gen_ai.request.model", "gen_ai.response.model")
INPUT_TOKEN_KEYS = ("llm.input_tokens", "gen_ai.usage.input_tokens")
OUTPUT_TOKEN_KEYS = ("llm.output_tokens", "gen_ai.usage.output_tokens")


def any_value(value: Any) -> Any:
    if not isinstance(value, dict):
        return value
    for key in ("stringValue", "intValue", "doubleValue", "boolValue", "bytesValue"):
        if key in value:
            return value[key]
    if "arrayValue" in value:
        return [any_value(item) for item in value["arrayValue"].get("values", [])]
    if "kvlistValue" in value:
        return attributes(value["kvlistValue"].get("values", []))
    return value


def attributes(items: Iterable[dict]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for item in items or []:
        key = item.get("key")
        if key:
            result[key] = any_value(item.get("value"))
    return result


def first(mapping: dict[str, Any], keys: Iterable[str]) -> Any:
    for key in keys:
        value = mapping.get(key)
        if value is not None and value != "":
            return value
    return None


def readable_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith(("[", "{")):
            try:
                return readable_text(json.loads(stripped))
            except json.JSONDecodeError:
                pass
        return stripped
    if isinstance(value, list):
        parts = [readable_text(item) for item in value]
        return "\n".join(part for part in parts if part)
    if isinstance(value, dict):
        for key in ("text", "content", "message", "value"):
            if key in value:
                return readable_text(value[key])
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def trace_id_from_span(span: dict, attrs: dict[str, Any], fallback: str | None) -> str:
    if attrs.get("app.trace_id"):
        return str(attrs["app.trace_id"])
    encoded = span.get("traceId")
    if encoded:
        try:
            return base64.b64decode(encoded).hex()
        except (ValueError, TypeError):
            return str(encoded)
    return fallback or "unknown"


def iso_timestamp(nanoseconds: int | str | None) -> str | None:
    if nanoseconds is None:
        return None
    try:
        return datetime.fromtimestamp(int(nanoseconds) / 1_000_000_000, tz=timezone.utc).isoformat()
    except (ValueError, TypeError, OSError):
        return None


def normalize_tempo(payload: dict, source_file: str, fallback_trace_id: str | None = None) -> dict | None:
    spans: list[tuple[dict, dict[str, Any], dict[str, Any]]] = []
    for batch in payload.get("batches", payload.get("resourceSpans", [])):
        resource_attrs = attributes(batch.get("resource", {}).get("attributes", []))
        scope_groups = batch.get("scopeSpans", batch.get("instrumentationLibrarySpans", []))
        for group in scope_groups:
            for span in group.get("spans", []):
                spans.append((span, attributes(span.get("attributes", [])), resource_attrs))

    if not spans:
        return None

    content_span = None
    for candidate in spans:
        attrs = candidate[1]
        if first(attrs, QUESTION_KEYS) is not None or first(attrs, ANSWER_KEYS) is not None:
            content_span = candidate
            break
    if content_span is None:
        return None

    span, attrs, resource_attrs = content_span
    starts = [int(item[0]["startTimeUnixNano"]) for item in spans if item[0].get("startTimeUnixNano")]
    ends = [int(item[0]["endTimeUnixNano"]) for item in spans if item[0].get("endTimeUnixNano")]
    duration_ms = (max(ends) - min(starts)) / 1_000_000 if starts and ends else None

    error_messages = []
    has_error = False
    for raw_span, _, _ in spans:
        status = raw_span.get("status") or {}
        if status.get("code") in (2, "2", "STATUS_CODE_ERROR"):
            has_error = True
            if status.get("message"):
                error_messages.append(str(status["message"]))
        for event in raw_span.get("events", []):
            if event.get("name") == "exception":
                has_error = True
                event_attrs = attributes(event.get("attributes", []))
                message = event_attrs.get("exception.message") or event_attrs.get("exception.type")
                if message:
                    error_messages.append(str(message))

    return {
        "trace_id": trace_id_from_span(span, attrs, fallback_trace_id),
        "timestamp": iso_timestamp(min(starts) if starts else span.get("startTimeUnixNano")),
        "duration_ms": round(duration_ms, 3) if duration_ms is not None else None,
        "status": "error" if has_error else "ok",
        "question": readable_text(first(attrs, QUESTION_KEYS)),
        "answer": readable_text(first(attrs, ANSWER_KEYS)),
        "model": first(attrs, MODEL_KEYS) or resource_attrs.get("gen_ai.request.model"),
        "input_tokens": first(attrs, INPUT_TOKEN_KEYS),
        "output_tokens": first(attrs, OUTPUT_TOKEN_KEYS),
        "error": "; ".join(dict.fromkeys(error_messages)) or None,
        "source_file": source_file,
    }


def normalize_record(record: dict, source_file: str) -> dict | None:
    if "batches" in record or "resourceSpans" in record:
        return normalize_tempo(record, source_file)
    if "question" not in record or "answer" not in record:
        return None
    return {
        "trace_id": str(record.get("trace_id") or record.get("traceId") or "unknown"),
        "timestamp": record.get("timestamp"),
        "duration_ms": record.get("duration_ms"),
        "status": record.get("status", "ok"),
        "question": readable_text(record.get("question")),
        "answer": readable_text(record.get("answer")),
        "model": record.get("model"),
        "input_tokens": record.get("input_tokens"),
        "output_tokens": record.get("output_tokens"),
        "error": record.get("error"),
        "source_file": record.get("source_file", source_file),
    }


def records_from_json(data: Any, source_file: str) -> list[dict]:
    if isinstance(data, list):
        candidates = data
    elif isinstance(data, dict) and data.get("format") == "tempo-trace-export-v1":
        records = []
        for item in data.get("traces", []):
            record = normalize_tempo(item.get("trace", {}), source_file, item.get("trace_id"))
            if record:
                records.append(record)
        return records
    elif isinstance(data, dict) and isinstance(data.get("records"), list):
        candidates = data["records"]
    elif isinstance(data, dict):
        candidates = [data]
    else:
        candidates = []

    records = []
    for candidate in candidates:
        if isinstance(candidate, dict):
            record = normalize_record(candidate, source_file)
            if record:
                records.append(record)
    return records


def read_file(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    try:
        return records_from_json(json.loads(text), path.name)
    except json.JSONDecodeError:
        records = []
        for line_number, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                candidate = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
            if isinstance(candidate, dict):
                record = normalize_record(candidate, path.name)
                if record:
                    records.append(record)
        return records


def input_files(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    if path.is_dir():
        return sorted(file for file in path.rglob("*") if file.suffix.lower() in {".json", ".jsonl"})
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    files = input_files(args.input)
    if not files:
        print(f"No JSON or JSONL files found at {args.input}", file=sys.stderr)
        return 1

    records = []
    unsupported = []
    for path in files:
        try:
            parsed = read_file(path)
        except (OSError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
        if parsed:
            records.extend(parsed)
        else:
            unsupported.append(path)

    if not records:
        print(
            "No supported trace records found. Ask the agent to inspect representative "
            "records and map them to the normalized format documented in SKILL.md.",
            file=sys.stderr,
        )
        return 2

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as output:
        for record in records:
            output.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Wrote {len(records)} normalized traces to {args.output}")
    if unsupported:
        names = ", ".join(str(path) for path in unsupported)
        print(f"Skipped unsupported files: {names}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
