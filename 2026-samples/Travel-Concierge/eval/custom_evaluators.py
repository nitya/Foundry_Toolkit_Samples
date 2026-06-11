"""
eval/custom_evaluators.py — Custom code-based evaluator
==============================================================================
Built-in evaluators (TaskAdherence, ToolCallAccuracy, ...) cover the generic
quality questions. But our concierge has a *domain-specific* requirement that no
built-in can know about:

    "When the traveler asks for a full trip (flight + hotel + car), the final
     plan must actually cover all three parts."

That is an objective, rule-based check — perfect for a **custom code-based
evaluator**. Per the Azure AI Evaluation SDK, an evaluator is just a callable
class: `__init__` for setup, `__call__` for the per-row scoring logic.

The `__call__` returns a dict of metric_name -> value. The `evaluate()` API
aggregates these across the dataset automatically.
==============================================================================
"""

from __future__ import annotations


class TripPlanCompletenessEvaluator:
    """Checks that the response covers every trip component the user asked for.

    Inputs (mapped from the dataset via column_mapping in evaluate.py):
      response        — the agent's final trip plan (text)
      expected_topics — list like ["flight", "hotel", "car"]

    Output:
      completeness            — fraction of expected topics actually covered (0-1)
      completeness_pass       — 1 if all expected topics covered, else 0
      missing_topics_count    — how many expected topics were missing
    """

    # Keywords that indicate a topic is addressed in the plan text.
    _TOPIC_KEYWORDS = {
        "flight": ("flight", "airline", "non-stop", "nonstop", "depart", "✈"),
        "hotel": ("hotel", "night", "star", "ryokan", "suites", "inn", "🏨"),
        "car": ("car", "rental", "vehicle", "transmission", "suv", "🚗"),
    }

    def __init__(self) -> None:
        # No model needed — this is a deterministic, code-based check.
        pass

    def __call__(self, *, response: str, expected_topics: list | str = "", **kwargs) -> dict:
        if isinstance(expected_topics, str):
            expected = [t.strip() for t in expected_topics.split(",") if t.strip()]
        else:
            expected = list(expected_topics or [])

        if not expected:
            # Nothing required → trivially complete.
            return {
                "completeness": 1.0,
                "completeness_pass": 1.0,
                "missing_topics_count": 0.0,
            }

        text = (response or "").lower()
        covered = 0
        for topic in expected:
            keywords = self._TOPIC_KEYWORDS.get(topic, (topic,))
            if any(k.lower() in text for k in keywords):
                covered += 1

        completeness = covered / len(expected)
        return {
            "completeness": round(completeness, 3),
            "completeness_pass": 1.0 if covered == len(expected) else 0.0,
            "missing_topics_count": float(len(expected) - covered),
        }
