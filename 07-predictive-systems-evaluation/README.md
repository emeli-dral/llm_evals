# Evaluating Predictive Systems

Two notebooks evaluate the same task on τ-bench agent traces: deciding whether a completed run needs human review.

| Notebook | What it compares | Supplied predictions |
| --- | --- | --- |
| [Binary classification](predictive_tasks_binary_classification_labels.ipynb) | Majority and tool-rule baselines, logistic regression, and GPT | [GPT labels](artifacts/binary_gpt_predictions.csv) |
| [Probabilistic classification](predictive_tasks_binary_classification_probabilities.ipynb) | Logistic regression and Jev review probabilities | [Jev probabilities](artifacts/probabilistic_jev_predictions.csv) |

## Run the examples

From the repository root, run:

```bash
cd 07-predictive-systems-evaluation
python -m pip install -r requirements.txt
jupyter notebook
```

Open either notebook and run all cells. No API keys are needed: the notebooks read the supplied CSVs, download the pinned τ-bench data into `data/tau_bench/` if missing, and write their Evidently HTML reports to `artifacts/`.

To regenerate predictions instead, set `OPENAI_API_KEY` or `TYPESAFE_API_KEY` in your environment and enable `RUN_GPT_LIVE` or `RUN_JEV_LIVE` in the corresponding notebook. This makes paid API calls and replaces that notebook's CSV.
