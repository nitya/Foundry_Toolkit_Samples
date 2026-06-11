"""
eval/evaluate.py — Local evaluation with the Azure AI Evaluation SDK
==============================================================================
Step 2 of local evaluation: score the responses collected by `run_agent.py`
using the `azure-ai-evaluation` SDK and its single `evaluate()` API.

We combine:
  • Built-in evaluators (LLM-as-judge):
      - TaskAdherenceEvaluator   — did the agent do what was asked?
      - ToolCallAccuracyEvaluator— did it call the right tools correctly?
  • A custom code-based evaluator:
      - TripPlanCompletenessEvaluator — did it cover every requested component?

The built-in prompt-based evaluators need a model ("judge"). We reuse the same
Foundry-hosted Cohere command-a deployment via OpenAIModelConfiguration.

Usage:
    python -m eval.run_agent          # 1) collect responses → eval/responses.jsonl
    python -m eval.evaluate           # 2) score them → eval/results.json

Open results in the Foundry Toolkit Evaluation viewer, or read results.json.
==============================================================================
"""

from __future__ import annotations

import argparse
import os
import pathlib

try:
    from dotenv import load_dotenv

    load_dotenv(override=False)
except ImportError:
    pass

from azure.ai.evaluation import (
    OpenAIModelConfiguration,
    TaskAdherenceEvaluator,
    ToolCallAccuracyEvaluator,
    evaluate,
)

from eval.custom_evaluators import TripPlanCompletenessEvaluator

_HERE = pathlib.Path(__file__).parent


def _judge_model_config() -> OpenAIModelConfiguration:
    """Configure the judge model — reuse our Foundry command-a deployment."""
    endpoint = os.getenv("MODEL_ENDPOINT", "").rstrip("/")
    api_key = os.getenv("MODEL_API_KEY", "")
    model = os.getenv("MODEL_DEPLOYMENT_NAME", "command-a")

    if not endpoint or not api_key:
        raise EnvironmentError(
            "evaluate.py needs MODEL_ENDPOINT and MODEL_API_KEY set in .env "
            "(the built-in evaluators use an LLM judge). "
            "For keyless setups, deploy a judge model and supply a key, or adapt "
            "this to AzureOpenAIModelConfiguration with a credential."
        )

    # type='openai' is required for OpenAIModelConfiguration.
    return OpenAIModelConfiguration(
        type="openai",
        model=model,
        base_url=endpoint,
        api_key=api_key,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate collected agent responses")
    parser.add_argument("--data", default=str(_HERE / "responses.jsonl"))
    parser.add_argument("--out", default=str(_HERE / "results.json"))
    args = parser.parse_args()

    model_config = _judge_model_config()

    # Build the evaluator set.
    task_adherence = TaskAdherenceEvaluator(model_config=model_config)
    tool_accuracy = ToolCallAccuracyEvaluator(model_config=model_config)
    completeness = TripPlanCompletenessEvaluator()  # custom, code-based

    # Single evaluate() call handles all evaluators + aggregation.
    result = evaluate(
        data=args.data,
        evaluators={
            "task_adherence": task_adherence,
            "tool_accuracy": tool_accuracy,
            "trip_completeness": completeness,
        },
        evaluator_config={
            "task_adherence": {
                "column_mapping": {
                    "query": "${data.query}",
                    "response": "${data.response}",
                    "tool_definitions": "${data.tool_definitions}",
                }
            },
            "tool_accuracy": {
                "column_mapping": {
                    "query": "${data.query}",
                    "tool_calls": "${data.tool_calls}",
                    "tool_definitions": "${data.tool_definitions}",
                    "response": "${data.response}",
                }
            },
            "trip_completeness": {
                "column_mapping": {
                    "response": "${data.response}",
                    "expected_topics": "${data.expected_topics}",
                }
            },
        },
        output_path=args.out,
    )

    print("\n──────── Aggregate metrics ────────")
    for metric, value in result.get("metrics", {}).items():
        print(f"  {metric}: {value}")
    print(f"\n✅ Full results written to {args.out}")


if __name__ == "__main__":
    main()
