# Evaluating Predictive Systems

Five notebooks cover review decisions, review routing, token budget forecasting, and tool ranking using τ-bench, τ²-bench, and ToolRet.

| Notebook | What it compares | Supplied predictions | Interactive report |
| --- | --- | --- | --- |
| [Binary classification](binary_classification_labels.ipynb) | Majority and tool-rule baselines, logistic regression, and GPT | [GPT labels](artifacts/binary_gpt_predictions.csv) | [GPT vs. logistic regression](https://emeli-dral.github.io/llm_evals/evidently_gpt_vs_logistic_labels.html) |
| [Probabilistic classification](binary_classification_probabilities.ipynb) | Logistic regression and Jev review probabilities | [Jev probabilities](artifacts/probabilistic_jev_predictions.csv) | [Jev vs. logistic regression](https://emeli-dral.github.io/llm_evals/evidently_jev_vs_logistic_probabilities.html) |
| [Multiclass classification](multiclass_classification_routing.ipynb) | Logistic regression, balanced logistic regression, and Jev for review routing | [Jev routes](artifacts/multiclass_jev_predictions.csv) | [Balanced vs. plain logistic regression](https://emeli-dral.github.io/llm_evals/evidently_balanced_vs_logistic_multiclass.html); [Jev vs. logistic regression](https://emeli-dral.github.io/llm_evals/evidently_jev_vs_logistic_multiclass.html) |
| [Forecasting agent token usage](regression_token_budget.ipynb) | Ridge and P90 quantile regression for token budgets | — (trained locally) | [P90 quantile regression vs. Ridge](https://emeli-dral.github.io/llm_evals/evidently_quantile_vs_ridge_token_usage.html) |
| [Ranking tools for an agent](ranking_tool_retrieval.ipynb) | BM25 and MiniLM on single- and multi-tool requests | — (ranked locally) | [MiniLM vs. BM25](https://emeli-dral.github.io/llm_evals/evidently_minilm_vs_bm25_tool_ranking.html) |

## Run the examples

From the repository root, run:

```bash
cd 07-predictive-systems-evaluation
python -m pip install -r requirements.txt
jupyter notebook
```

Open a notebook and run all cells. No API keys are needed. The classification examples read the supplied CSVs and download missing τ-bench data into `data/tau_bench/`. The regression example fits both models locally and downloads the pinned τ²-bench runs into `data/tau2_bench/` if missing. On its first run, the ranking example downloads the pinned ToolRet data into `data/toolret/` and fetches MiniLM, then ranks tools locally on CPU. All notebooks write their Evidently reports to `artifacts/`.

To regenerate predictions instead, set `OPENAI_API_KEY` or `TYPESAFE_API_KEY` in your environment. Enable `RUN_GPT_LIVE` for binary labels, `RUN_JEV_LIVE` for probabilities, or set `JEV_SOURCE = "live"` for multiclass routing. This makes paid API calls and replaces that notebook's CSV.

If ToolRet cannot be downloaded, the ranking notebook falls back to a [snapshot of ranks and relevance labels](data/toolret/ranking_snapshot.jsonl). Set `USE_SAVED_RANKINGS = True` to skip both data and model downloads. The snapshot reproduces the ranking metrics and report, not the latency measurements.
