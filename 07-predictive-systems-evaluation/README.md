# Evaluating Predictive Systems

Two notebooks evaluate the same task on τ-bench agent traces: deciding whether a completed run needs human review.

| Notebook | What it compares | Supplied predictions | Interactive report |
| --- | --- | --- | --- |
| [Binary classification](binary_classification_labels.ipynb) | Majority and tool-rule baselines, logistic regression, and GPT | [GPT labels](artifacts/binary_gpt_predictions.csv) | [GPT vs. logistic regression](https://emeli-dral.github.io/llm_evals/evidently_gpt_vs_logistic_labels.html) |
| [Probabilistic classification](binary_classification_probabilities.ipynb) | Logistic regression and Jev review probabilities | [Jev probabilities](artifacts/probabilistic_jev_predictions.csv) | [Jev vs. logistic regression](https://emeli-dral.github.io/llm_evals/evidently_jev_vs_logistic_probabilities.html) |

## Run the examples

From the repository root, run:

```bash
cd 07-predictive-systems-evaluation
python -m pip install -r requirements.txt
jupyter notebook
```

Open either notebook and run all cells. No API keys are needed: the notebooks read the supplied CSVs, download the pinned τ-bench data into `data/tau_bench/` if missing, and write their Evidently HTML reports to `artifacts/`.

To regenerate predictions instead, set `OPENAI_API_KEY` or `TYPESAFE_API_KEY` in your environment and enable `RUN_GPT_LIVE` or `RUN_JEV_LIVE` in the corresponding notebook. This makes paid API calls and replaces that notebook's CSV.
