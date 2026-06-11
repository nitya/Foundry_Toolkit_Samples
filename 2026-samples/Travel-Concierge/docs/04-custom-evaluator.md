# Module 4 — Add a custom evaluator

> **Goal:** write a domain-specific evaluator the built-ins can't provide.
> **Foundry Toolkit features:** custom evaluators in the local eval flow.

---

## 4.1 Concepts

Built-in evaluators cover *generic* quality (task adherence, tool accuracy,
groundedness, ...). But every app has **domain-specific** requirements no
built-in can know. For ours:

> *When a traveler asks for a full trip (flight + hotel + car), the final plan
> must actually cover all three.*

That's an **objective, rule-based** check — a perfect **custom code-based
evaluator**.

```mermaid
flowchart TD
    Q{"Is the rule objective<br/>& measurable in code?"}
    Q -->|Yes| Code["Custom CODE-based evaluator<br/>(deterministic, no model)"]
    Q -->|No, needs judgement| Prompt["Custom PROMPT-based evaluator<br/>(LLM-as-judge)"]
```

An evaluator is just a **callable class**:
- `__init__()` — setup (config, model, file paths).
- `__call__()` — per-row scoring; returns a dict of `metric_name → value`.

The `evaluate()` API calls `__call__` for each row and aggregates the numbers.

---

## 4.2 The evaluator

See [`eval/custom_evaluators.py`](../eval/custom_evaluators.py). The
`TripPlanCompletenessEvaluator`:

- Takes `response` (the plan text) and `expected_topics` (e.g. `["flight","hotel","car"]`).
- Checks the text for keywords proving each topic was addressed.
- Returns:
  - `completeness` — fraction of topics covered (0–1)
  - `completeness_pass` — 1 if all covered, else 0
  - `missing_topics_count` — how many were missing

It needs **no model** — it's deterministic, fast, and free to run.

It is wired into the `evaluate()` call in [`eval/evaluate.py`](../eval/evaluate.py)
alongside the built-ins, with a `column_mapping` that feeds it the right fields:

```python
"trip_completeness": {
    "column_mapping": {
        "response": "${data.response}",
        "expected_topics": "${data.expected_topics}",
    }
}
```

---

## 4.3 Exercise: extend it

Add a new metric to `TripPlanCompletenessEvaluator` — for example
`shows_total_cost`, returning `1.0` if the plan includes a "Total" / "$" figure,
else `0.0`.

1. Edit `__call__` in [`eval/custom_evaluators.py`](../eval/custom_evaluators.py)
   to compute and add the new key to the returned dict.
2. Re-run:
   ```bash
   python -m eval.run_agent
   python -m eval.evaluate
   ```
3. Confirm your new metric appears in the aggregate output and `results.json`.

> 💡 **Custom PROMPT-based evaluators** (LLM-as-judge for subjective qualities
> like "friendliness") follow the same callable-class pattern but load a
> `.prompty` file with a model config. Use code-based whenever the rule is
> objective — it's cheaper and reproducible.

➡️ **Next:** [Module 5 — Optimize](05-optimize.md)
