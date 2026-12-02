# Evaluating Predictive Systems

Three notebooks use τ-bench agent traces to evaluate whether a completed run needs human review and where to start that review.

| Notebook | What it compares | Supplied predictions | Interactive report |
| --- | --- | --- | --- |
| [Binary classification](binary_classification_labels.ipynb) | Majority and tool-rule baselines, logistic regression, and GPT | [GPT labels](artifacts/binary_gpt_predictions.csv) | [GPT vs. logistic regression](https://emeli-dral.github.io/llm_evals/evidently_gpt_vs_logistic_labels.html) |
| [Probabilistic classification](binary_classification_probabilities.ipynb) | Logistic regression and Jev review probabilities | [Jev probabilities](artifacts/probabilistic_jev_predictions.csv) | [Jev vs. logistic regression](https://emeli-dral.github.io/llm_evals/evidently_jev_vs_logistic_probabilities.html) |
| [Multiclass classification](multiclass_classification_routing.ipynb) | Logistic regression, balanced logistic regression, and Jev for review routing | [Jev routes](artifacts/multiclass_jev_predictions.csv) | [Balanced vs. plain logistic regression](https://emeli-dral.github.io/llm_evals/evidently_balanced_vs_logistic_multiclass.html); [Jev vs. logistic regression](https://emeli-dral.github.io/llm_evals/evidently_jev_vs_logistic_multiclass.html) |

## Run the examples

From the repository root, run:

```bash
cd 07-predictive-systems-evaluation
python -m pip install -r requirements.txt
jupyter notebook
```

Open a notebook and run all cells. No API keys are needed: the notebooks read the supplied CSVs, download the pinned τ-bench data into `data/tau_bench/` if missing, and write their Evidently HTML reports to `artifacts/`.

To regenerate predictions instead, set `OPENAI_API_KEY` or `TYPESAFE_API_KEY` in your environment. Enable `RUN_GPT_LIVE` for binary labels, `RUN_JEV_LIVE` for probabilities, or set `JEV_SOURCE = "live"` for multiclass routing. This makes paid API calls and replaces that notebook's CSV.
