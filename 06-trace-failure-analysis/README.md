# LLM Trace Failure Analysis

This project uses an agent to inspect LLM traces, find recurring failure modes, and create a standalone HTML report with concrete examples. It works directly from trace files and does not require the metrics, database, or source code from the monitoring example.

The repository includes:

- `sample-traces.json`: 56 sanitized Tempo traces from one real LLM run;
- `SKILL.md`: provider-agnostic analysis instructions for the agent;
- `findings.json`: structured findings produced from the sample;
- `report.html`: a ready-to-open report.

All Python utilities use the standard library, so there is nothing to install. Python 3.10 or newer is recommended.

## Run the bundled example

Open this directory in Codex, Claude Code, or another coding agent that can read and write local files. Give it this prompt:

```text
Read SKILL.md and follow it to analyze sample-traces.json.
Regenerate findings.json and report.html.
```

The agent will:

1. run `prepare_traces.py` to create `normalized-traces.jsonl`;
2. inspect all normalized interactions and write `findings.json`;
3. run `render_report.py` to rebuild `report.html`.

Open `report.html` in a browser when it finishes. On macOS:

```bash
open report.html
```

The report has no external dependencies and does not need a web server.

## Analyze your own traces

Your trace file can live anywhere the agent can access. For example, copy it into this directory:

```bash
cp /path/to/your-traces.json my-traces.json
```

Then ask the agent:

```text
Read SKILL.md and follow it to analyze my-traces.json.
Regenerate findings.json and report.html.
```

`prepare_traces.py` directly supports Tempo/OpenTelemetry exports and the normalized JSON/JSONL format documented in `SKILL.md`. If the structure is unfamiliar, the skill tells the agent to inspect representative records and map them to the same small internal format without changing the original file.

You can also run the normalization step yourself:

```bash
python prepare_traces.py \
  --input my-traces.json \
  --output normalized-traces.jsonl
```

## Fetch traces from the monitoring example

First make sure the previous monitoring project's `.env` contains `OPENAI_API_KEY`. For a single background LLM pass with no simulated errors, run this from that project's directory:

```bash
ERROR_PROBABILITY=0 docker compose \
  -f docker-compose.yml \
  -f docker-compose.llm.yml \
  up --build -d
```

The LLM-mode load generator makes one pass by default. Wait until `loadgen` shows `Exited (0)`:

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.llm.yml \
  ps -a
```

Tempo must remain running on `http://localhost:3200` while traces are exported.

Return to this directory and export the latest traces:

```bash
python fetch_tempo_traces.py \
  --tempo-url http://localhost:3200 \
  --service llm-support \
  --limit 100 \
  --output my-traces.json
```

Add `--force` if `my-traces.json` already exists and should be replaced. Then use the own-traces prompt above.

When the export is finished, return to the monitoring project's directory and stop the stack without deleting its data:

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.llm.yml \
  down
```

If you want an entirely clean run in the monitoring project, remove its existing Docker volumes before starting it:

```bash
docker compose down -v --remove-orphans
```

This permanently deletes that project's stored PostgreSQL data, Prometheus metrics, Tempo traces, and Grafana state.

## Run the deterministic steps manually

Normalize the bundled sample:

```bash
python prepare_traces.py \
  --input sample-traces.json \
  --output normalized-traces.jsonl
```

After the agent writes `findings.json`, rebuild the HTML:

```bash
python render_report.py \
  --input findings.json \
  --output report.html
```

`normalized-traces.jsonl` is working data and is ignored by Git.

## Project files

```text
06-trace-failure-analysis/
├── README.md
├── SKILL.md
├── sample-traces.json
├── fetch_tempo_traces.py
├── prepare_traces.py
├── render_report.py
├── findings.json
├── report.html
└── .gitignore
```

## Privacy

Trace attributes can contain prompts, answers, personal data, tokens, or application metadata. Inspect and redact traces before sharing or committing them. The bundled sample contains only synthetic support questions and answers, and the report does not copy unrelated trace attributes.
