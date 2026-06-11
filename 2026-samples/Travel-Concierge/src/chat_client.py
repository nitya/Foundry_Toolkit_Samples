"""
src/chat_client.py
==============================================================================
Builds the Microsoft Agent Framework (MAF) chat client used by every agent in
this workshop.

We target **Cohere `command-a`** deployed on **Microsoft Foundry**.

Foundry serves catalog models (like Cohere command-a) through an
**OpenAI-compatible** inference endpoint, so the cleanest MAF client is
`OpenAIChatClient` pointed at that endpoint via `base_url`.

⚠️ Reserved environment variables
----------------------------------
The Foundry platform injects and reserves any variable starting with
`FOUNDRY_*` or `AGENT_*` (plus `PORT`, `OTEL_EXPORTER_OTLP_ENDPOINT`,
`APPLICATIONINSIGHTS_CONNECTION_STRING`, ...). We therefore use NON-reserved
names for our own config so they never collide with platform-injected values:

    MODEL_ENDPOINT          e.g. https://<your-resource>.services.ai.azure.com/openai/v1
    MODEL_API_KEY           the key shown on the deployment's "Endpoint" page
    MODEL_DEPLOYMENT_NAME   the deployment name you chose, e.g. "command-a"

How to get these:
  1. Open the Foundry Toolkit Model Catalog (command "Foundry Toolkit: Show
     model catalog", id `ai-mlstudio.models`), or use its Activity Bar view.
  2. Find "Cohere command-a" and deploy it to your Foundry project.
  3. Copy the target URI + key from the deployment's Endpoint page into .env.

Keyless auth (Microsoft Entra ID) is the production-recommended path — set
MODEL_API_KEY empty and the factory falls back to DefaultAzureCredential.
==============================================================================
"""

from __future__ import annotations

import os


def build_chat_client():
    """Return a MAF chat client bound to Cohere command-a on Foundry."""
    from agent_framework.openai import OpenAIChatClient

    endpoint = os.getenv("MODEL_ENDPOINT", "").rstrip("/")
    api_key = os.getenv("MODEL_API_KEY", "")
    model_id = os.getenv("MODEL_DEPLOYMENT_NAME", "command-a")

    if not endpoint:
        raise EnvironmentError(
            "MODEL_ENDPOINT is not set. Deploy Cohere command-a in the Foundry "
            "Toolkit Model Catalog and copy the target URI into your .env file."
        )

    if api_key:
        # ── Local development: API-key auth ──────────────────────────────
        # OpenAIChatClient talks to any OpenAI-compatible /chat/completions API.
        return OpenAIChatClient(
            base_url=endpoint,
            api_key=api_key,
            model_id=model_id,
        )

    # ── Production-recommended: keyless Microsoft Entra ID auth ──────────
    # DefaultAzureCredential locally, ManagedIdentityCredential in Foundry.
    from azure.identity import DefaultAzureCredential, get_bearer_token_provider

    token_provider = get_bearer_token_provider(
        DefaultAzureCredential(),
        "https://cognitiveservices.azure.com/.default",
    )
    return OpenAIChatClient(
        base_url=endpoint,
        azure_ad_token_provider=token_provider,
        model_id=model_id,
    )


def active_model_info() -> dict[str, str]:
    """Small helper used for logging / health endpoints."""
    return {
        "model": os.getenv("MODEL_DEPLOYMENT_NAME", "command-a"),
        "endpoint": os.getenv("MODEL_ENDPOINT", "(unset)"),
        "host": "Microsoft Foundry",
    }
