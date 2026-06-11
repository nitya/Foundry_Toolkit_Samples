# Module 5 — Optimize (one round)

> **Goal:** use evaluation results to improve the agent, then re-evaluate to
> prove the gain. **Foundry Toolkit features:** the eval-driven optimization loop.

---

## 5.1 Concepts

**Optimization** is the feedback loop that turns evaluation numbers into a
better agent. The cardinal rule: **change one thing, then re-measure**.

```mermaid
flowchart LR
    E1["Evaluate<br/>(baseline)"] --> A["Analyze failures<br/>in results.json"]
    A --> C["Change ONE thing<br/>(usually instructions)"]
    C --> E2["Re-evaluate"]
    E2 --> Cmp{"Better?"}
    Cmp -->|Yes| Keep["Keep the change"]
    Cmp -->|No| Revert["Revert & try another"]
```

The cheapest, highest-leverage knob is usually the agent's **instructions**
(its system prompt). For agents, instruction tweaks often beat model swaps.

---

## 5.2 Exercise: a guided optimization round

**Step 1 — Establish a baseline.** If you haven't already:

```bash
python -m eval.run_agent
python -m eval.evaluate
cp eval/results.json eval/results.baseline.json   # save for comparison
```

Note the aggregate `trip_completeness.completeness` and `task_adherence` scores.

**Step 2 — Analyze.** Open `eval/results.json` and find rows where
`completeness_pass` is `0`. A common failure: on a full-trip request the
concierge answers about flights and hotels but forgets the car.

**Step 3 — Change one thing.** Strengthen the concierge instructions in
[`src/agents.py`](../src/agents.py). For example, make the all-three rule
explicit and add a self-check. Edit `CONCIERGE_INSTRUCTIONS`:

```text
# Add to the "How to work" section:
- If the traveler asks for a full trip, you MUST consult all THREE specialists
  (flights, hotel, car). Before answering, verify every requested component is
  present in your plan; if one is missing, consult that specialist first.
```

**Step 4 — Re-evaluate.**

```bash
python -m eval.run_agent
python -m eval.evaluate
```

**Step 5 — Compare.** Put the two runs side by side:

```bash
python - <<'PY'
import json
base = json.load(open("eval/results.baseline.json")).get("metrics", {})
new  = json.load(open("eval/results.json")).get("metrics", {})
for k in sorted(set(base) | set(new)):
    print(f"{k:35} baseline={base.get(k,'-'):<8} new={new.get(k,'-')}")
PY
```

Keep the change only if the metrics you care about improved without regressing
the others.

> 💡 **Beyond manual tuning:** Foundry also offers a **Prompt Optimizer** /
> **Agent Optimizer** that automate instruction tuning against an eval suite. The
> manual loop here teaches the same discipline: *measure → change one thing →
> re-measure.*

➡️ **Next:** [Module 6 — Deploy to Foundry](06-deploy.md)
