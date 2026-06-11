# Module 3 — Evaluate locally

> **Goal:** measure the agent's quality on a test dataset using the **Azure AI
> Evaluation SDK**. **Foundry Toolkit features:** Evaluation viewer, dataset
> tooling.

---

## 3.1 Concepts

**Evaluation** = scoring agent responses against a dataset using **evaluators**
(scorers). This answers "is my agent actually good?" with numbers instead of
vibes.

The recommended local-eval flow has two steps:

```mermaid
flowchart LR
    DS[("test_dataset.jsonl<br/>queries + expected topics")] --> Runner["run_agent.py<br/>(agent runner)"]
    Runner --> Resp[("responses.jsonl<br/>query + response + tool_calls")]
    Resp --> Eval["evaluate.py<br/>evaluate() API"]
    Eval --> Res[("results.json<br/>scores + aggregates")]
```

1. **Agent runner** ([`eval/run_agent.py`](../eval/run_agent.py)) — replays each
   dataset query through the *real* concierge and records the response, the
   **tool calls** it made, and the **tool definitions** it had available. This is
   the Foundry Toolkit "agent runner" best practice: evaluate real behavior.
2. **Evaluate** ([`eval/evaluate.py`](../eval/evaluate.py)) — runs the
   `evaluate()` API once over those responses with several evaluators.

**Evaluators used:**

| Evaluator | Type | Question it answers |
|-----------|------|---------------------|
| `TaskAdherenceEvaluator` | Built-in (LLM judge) | Did the response follow the user's request? |
| `ToolCallAccuracyEvaluator` | Built-in (LLM judge) | Did it call the right tools with the right args? |
| `TripPlanCompletenessEvaluator` | **Custom** (code) | Did the plan cover every requested component? (Module 4) |

> **LLM-as-judge:** built-in prompt-based evaluators use a model to grade
> responses. We reuse our `command-a` deployment as the judge via
> `OpenAIModelConfiguration` — see [`eval/evaluate.py`](../eval/evaluate.py).

---

## 3.2 Exercise: run the evaluation

```bash
# 1) Collect real responses from the agent
python -m eval.run_agent

# 2) Score them with the evaluate() API
python -m eval.evaluate
```

You'll see aggregate metrics printed, and full per-row results saved to
`eval/results.json`.

---

## 3.3 Exercise: inspect the dataset

Open [`eval/test_dataset.jsonl`](../eval/test_dataset.jsonl). Each line is one
**test case**:

```json
{"query": "...", "expected_topics": ["flight", "hotel", "car"]}
```

Add your own case (e.g. a London business trip) and re-run the two commands.
Note how `expected_topics` drives the custom completeness evaluator.

> 💡 **Tip:** Keep datasets in **JSONL** (one JSON object per line) — the
> `evaluate()` API requires it. Never include timestamp fields; they break the SDK.

---

## 3.4 Read the results

`results.json` contains:
- **Row-level** scores + reasons for each query (great for finding failures).
- **Aggregate** metrics across the dataset (computed automatically by `evaluate()`).

Look for any case where `trip_completeness.completeness_pass` is `0` — that's a
gap we'll target when optimizing in Module 5.

---

## 3.5 Foundry Toolkit evaluation UI (optional)

Beyond the SDK, the Foundry Toolkit ships visual evaluation tooling in its
Activity Bar **Evaluation** view. Useful Command Palette equivalents:

| Command | Title | What it does |
|---------|-------|--------------|
| `ai-mlstudio.evaluation.generateTestCases` | **Foundry Toolkit: Generate Test Cases with Copilot** | Bootstrap a dataset with Copilot. |
| `ai-mlstudio.evaluation.openDataset` | **Foundry Toolkit: Open Dataset** | Open a dataset for editing. |
| `ai-mlstudio.treeView.evaluation.openInDataViewer` | **Foundry Toolkit: Open in Data Viewer** | Browse results as a table. |
| `ai-mlstudio.evaluation.analyzeResults` | **Foundry Toolkit: Analyze Evaluation Results** | Visualize scores and failures. |
| `ai-mlstudio.command.submitEvaluation` | **Foundry Toolkit: Submit Evaluation to Microsoft Foundry** | Run the same eval in the cloud. |

> 💡 Try **Open in Data Viewer** on `eval/results.json` to inspect per-row
> scores visually instead of reading raw JSON.

➡️ **Next:** [Module 4 — Add a custom evaluator](04-custom-evaluator.md)
