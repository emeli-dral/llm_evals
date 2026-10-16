#!/usr/bin/env python3
"""Render structured LLM trace findings as a self-contained HTML report."""

from __future__ import annotations

import argparse
import html
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}

REPORT_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{TITLE}}</title>
  <style>
    :root { --ink:#15221d; --muted:#65736c; --paper:#f5f1e8; --card:#fffdf8; --line:#ddd6c8; --green:#176b52; --amber:#d68a21; --red:#b74738; }
    * { box-sizing:border-box; }
    body { margin:0; color:var(--ink); background:var(--paper); font:15px/1.55 Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }
    main { width:min(1120px,calc(100% - 32px)); margin:0 auto; padding:48px 0 72px; }
    header { display:grid; grid-template-columns:1.6fr 1fr; gap:40px; align-items:end; margin-bottom:28px; }
    .eyebrow { color:var(--green); font-size:12px; font-weight:800; letter-spacing:.14em; text-transform:uppercase; }
    h1 { margin:.25rem 0 .5rem; font:700 clamp(34px,5vw,62px)/1.02 Georgia,serif; letter-spacing:-.035em; }
    .subtitle,.meta,.trace-id,footer { color:var(--muted); }
    .meta { font-size:13px; }
    .stats { display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:26px 0; }
    .stat,.panel,.finding-card { background:var(--card); border:1px solid var(--line); border-radius:16px; box-shadow:0 8px 24px rgba(44,43,35,.05); }
    .stat,.panel,.finding-card { padding:22px; }
    .stat strong { display:block; font:700 30px/1 Georgia,serif; }
    .stat span { display:block; margin-top:8px; color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.08em; }
    .grid { display:grid; grid-template-columns:1fr 1fr; gap:18px; margin-bottom:30px; }
    h2 { margin:0 0 18px; font:700 24px/1.2 Georgia,serif; }
    .mode-row { margin:14px 0; }
    .mode-label { display:flex; justify-content:space-between; gap:12px; margin-bottom:5px; text-transform:capitalize; }
    .bar-track { height:9px; overflow:hidden; border-radius:99px; background:#e8e2d7; }
    .bar { height:100%; border-radius:99px; background:var(--green); }
    .notes { margin:0; padding-left:20px; color:var(--muted); }
    .finding-card { margin:14px 0; border-left:5px solid var(--amber); }
    .finding-card.severity-high { border-left-color:var(--red); }
    .finding-card.severity-low { border-left-color:var(--green); }
    .finding-heading { display:flex; justify-content:space-between; gap:18px; align-items:start; }
    .mode { font:700 20px/1.2 Georgia,serif; text-transform:capitalize; }
    .badges { display:flex; flex-wrap:wrap; gap:6px; justify-content:flex-end; }
    .badges span { padding:4px 8px; border-radius:99px; background:#eee8dc; color:#594f42; font-size:11px; text-transform:uppercase; letter-spacing:.06em; }
    .trace-id { margin:6px 0 16px; font:12px ui-monospace,SFMono-Regular,Menlo,monospace; overflow-wrap:anywhere; }
    .exchange { display:grid; grid-template-columns:1fr 1fr; gap:12px; }
    .exchange > div { padding:14px; border-radius:12px; background:#f6f2e9; }
    .exchange p { margin:5px 0 0; white-space:pre-wrap; }
    .speaker { color:var(--green); font-size:11px; font-weight:800; letter-spacing:.09em; text-transform:uppercase; }
    .evidence,.recommendation { margin-bottom:0; }
    .empty { color:var(--muted); font-style:italic; }
    footer { margin-top:34px; font-size:12px; }
    @media (max-width:760px) { header,.grid,.exchange { grid-template-columns:1fr; } .stats { grid-template-columns:1fr 1fr; } .finding-heading { display:block; } .badges { justify-content:flex-start; margin-top:10px; } }
  </style>
</head>
<body>
  <main>
    <header>
      <div>
        <div class="eyebrow">Trace review</div>
        <h1>{{TITLE}}</h1>
        <div class="subtitle">Evidence-led review of questions, answers, and operational trace status.</div>
      </div>
      <div class="meta"><strong>Source:</strong> {{SOURCE}}<br><strong>Generated:</strong> {{GENERATED_AT}}</div>
    </header>
    <section class="stats">
      <div class="stat"><strong>{{TOTAL_TRACES}}</strong><span>Traces analyzed</span></div>
      <div class="stat"><strong>{{AFFECTED_TRACES}}</strong><span>Traces flagged</span></div>
      <div class="stat"><strong>{{AFFECTED_RATE}}</strong><span>Flagged rate</span></div>
      <div class="stat"><strong>{{FINDING_COUNT}}</strong><span>Total findings</span></div>
    </section>
    <section class="grid">
      <div class="panel"><h2>Failure modes</h2>{{MODES}}</div>
      <div class="panel"><h2>How to read this report</h2><ul class="notes">{{NOTES}}</ul></div>
    </section>
    <section><h2>Trace evidence</h2>{{FINDINGS}}</section>
    <footer>Generated locally from structured findings. The HTML file has no external dependencies.</footer>
  </main>
</body>
</html>
"""


def escape(value: object) -> str:
    return html.escape("" if value is None else str(value))


def finding_card(finding: dict) -> str:
    severity = str(finding.get("severity", "medium")).lower()
    confidence = str(finding.get("confidence", "medium")).lower()
    recommendation = finding.get("recommendation")
    recommendation_html = ""
    if recommendation:
        recommendation_html = f'<p class="recommendation"><strong>Next step:</strong> {escape(recommendation)}</p>'
    return f"""
      <article class="finding-card severity-{escape(severity)}">
        <div class="finding-heading">
          <div><span class="mode">{escape(finding.get('failure_mode', 'other')).replace('_', ' ')}</span></div>
          <div class="badges"><span>{escape(severity)} severity</span><span>{escape(confidence)} confidence</span></div>
        </div>
        <div class="trace-id">Trace {escape(finding.get('trace_id', 'unknown'))}</div>
        <div class="exchange">
          <div><span class="speaker">Question</span><p>{escape(finding.get('question'))}</p></div>
          <div><span class="speaker">Answer</span><p>{escape(finding.get('answer'))}</p></div>
        </div>
        <p class="evidence"><strong>Why it was flagged:</strong> {escape(finding.get('evidence'))}</p>
        {recommendation_html}
      </article>
    """


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    data = json.loads(args.input.read_text(encoding="utf-8"))
    findings = data.get("findings", [])
    total_traces = int(data.get("total_traces", 0))
    affected = len({str(item.get("trace_id")) for item in findings})
    counts = Counter(str(item.get("failure_mode", "other")) for item in findings)
    max_count = max(counts.values(), default=1)

    modes_html = "".join(
        f"""
        <div class="mode-row">
          <div class="mode-label"><span>{escape(mode).replace('_', ' ')}</span><strong>{count}</strong></div>
          <div class="bar-track"><div class="bar" style="width: {100 * count / max_count:.1f}%"></div></div>
        </div>
        """
        for mode, count in counts.most_common()
    ) or '<p class="empty">No failure modes were found.</p>'

    sorted_findings = sorted(
        findings,
        key=lambda item: (SEVERITY_ORDER.get(str(item.get("severity", "medium")).lower(), 3), str(item.get("failure_mode", ""))),
    )
    findings_html = "".join(finding_card(item) for item in sorted_findings)
    if not findings_html:
        findings_html = '<p class="empty">No supported failures were found in this trace set.</p>'

    notes_html = "".join(f"<li>{escape(note)}</li>" for note in data.get("notes", []))
    if not notes_html:
        notes_html = "<li>No additional analysis notes.</li>"

    generated_at = data.get("generated_at") or datetime.now(timezone.utc).isoformat()
    template = REPORT_TEMPLATE
    replacements = {
        "{{TITLE}}": escape(data.get("title", "LLM Trace Failure Analysis")),
        "{{SOURCE}}": escape(data.get("source", args.input)),
        "{{GENERATED_AT}}": escape(generated_at),
        "{{TOTAL_TRACES}}": str(total_traces),
        "{{AFFECTED_TRACES}}": str(affected),
        "{{FINDING_COUNT}}": str(len(findings)),
        "{{AFFECTED_RATE}}": f"{(100 * affected / total_traces):.1f}%" if total_traces else "NA",
        "{{MODES}}": modes_html,
        "{{FINDINGS}}": findings_html,
        "{{NOTES}}": notes_html,
    }
    for marker, value in replacements.items():
        template = template.replace(marker, value)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(template, encoding="utf-8")
    print(f"Wrote report to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
