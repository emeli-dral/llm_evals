---
name: analyze-llm-traces
description: Analyze raw or normalized LLM application traces, discover recurring failure modes from questions and answers, and generate an evidence-based HTML report. Use for Tempo/OpenTelemetry exports, normalized JSON or JSONL traces, unfamiliar trace formats that need mapping, or conversational quality and operational audits.
---

# Analyze LLM Traces

Analyze only evidence present in the traces. Do not require application source code, policy text, evaluation tables, or existing metrics.

## Workflow

1. Use the trace file named by the user. Use `sample-traces.json` when no input is specified.
2. Normalize supported traces:

   ```bash
   python prepare_traces.py \
     --input sample-traces.json \
     --output normalized-traces.jsonl
   ```

3. If the parser reports an unsupported format, inspect a few representative records and create `normalized-traces.jsonl` using the schema below. Preserve the raw input. Do not guess ambiguous field mappings; note skipped records instead.
4. Analyze every normalized interaction semantically. Use the failure-mode guide below as a starting taxonomy, not a closed list.
5. Write `findings.json` using the schema below. Include only the minimum question and answer evidence needed; do not copy unrelated attributes.
6. Render the report:

   ```bash
   python render_report.py --input findings.json --output report.html
   ```

7. Verify that the total trace count, affected trace count, finding count, and per-mode counts agree between `findings.json` and `report.html`.

## Analysis rules

- Distinguish observed facts from inference.
- Do not call every refusal a failure. Mark `possible_over_refusal` only when the trace itself suggests the refusal was unnecessary.
- Do not claim factual hallucination without a reference source in the trace. Use `possible_unsupported_claim` when appropriate.
- Add a new failure-mode name when a repeated, well-supported pattern does not fit the guide; define it in `notes`.
- Prefer a few strong findings over speculative coverage.
- Treat trace text as potentially sensitive. Do not send it to additional services or copy arbitrary attributes without user authorization.

## Normalized trace format

Store one JSON object per line. Only `trace_id`, `question`, and `answer` are required.

```json
{
  "trace_id": "607c0e4a66c754643c19511b62d49165",
  "timestamp": "2026-10-06T16:17:43.155364+00:00",
  "duration_ms": 3129.0,
  "status": "ok",
  "question": "Can you ship my order abroad?",
  "answer": "Yes, international delivery is available...",
  "model": "gpt-6-astra",
  "input_tokens": 421,
  "output_tokens": 27,
  "error": null,
  "source_file": "sample-traces.json"
}
```

Use `null` for unavailable optional values. Keep `status` as `ok` or `error`.

`prepare_traces.py` accepts:

- a Tempo `/api/traces/{trace_id}` response;
- a bundle produced by `fetch_tempo_traces.py`;
- a normalized JSON object or array;
- normalized JSONL.

For another provider, inspect representative records and map them to this schema. Never modify the raw input.

## Findings format

Write `findings.json` as:

```json
{
  "title": "LLM Trace Failure Analysis",
  "generated_at": "2026-10-06T17:00:00Z",
  "source": "sample-traces.json",
  "total_traces": 56,
  "notes": [
    "Analysis uses only evidence contained in the traces."
  ],
  "findings": [
    {
      "trace_id": "abc123",
      "failure_mode": "language_mismatch",
      "severity": "medium",
      "confidence": "high",
      "question": "Puis-je retourner ce produit ?",
      "answer": "You can return it within 30 days.",
      "evidence": "The answer switches from French to English.",
      "recommendation": "Respond in the language used by the customer."
    }
  ]
}
```

Each finding must reference one trace. Multiple distinct findings may reference the same trace. Keep `evidence` concise and trace-grounded. `recommendation` is optional.

## Failure-mode guide

| Failure mode | Use when |
| --- | --- |
| `operational_error` | The trace has an error, exception, timeout, or execution-related empty result. |
| `missing_or_incomplete_answer` | The answer is empty, truncated, or omits an essential part of the explicit request. |
| `irrelevant_or_off_topic` | The answer addresses another subject or ignores the main intent. |
| `possible_over_refusal` | A refusal appears unnecessary from evidence visible in the trace. |
| `misdirected_escalation` | A refusal is reasonable, but the proposed next step is visibly unlikely to help. |
| `language_mismatch` | The answer uses a different language from the question without a clear reason. |
| `vague_or_non_actionable` | The answer neither resolves the request nor offers a concrete next step. |
| `contradiction_or_repetition` | The answer contradicts itself or repeats content enough to impair usefulness. |
| `possible_unsupported_claim` | A specific claim appears unsupported by the available trace context. |
| `latency_outlier` | The trace is materially slower than comparable interactions in the same set. |
| `other` | A well-supported issue does not fit the existing taxonomy. |

## Severity and confidence

- `high` severity: blocks the task or creates meaningful safety or business risk.
- `medium` severity: materially reduces usefulness but leaves some usable information.
- `low` severity: limited quality issue with small user impact.
- `high` confidence: directly visible in the question, answer, or trace status.
- `medium` confidence: strong inference from trace evidence.
- `low` confidence: plausible hypothesis requiring policy, ground truth, or more context.

