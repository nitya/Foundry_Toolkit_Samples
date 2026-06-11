"""
src/observability.py
==============================================================================
Local tracing for the Travel Concierge using OpenTelemetry, wired to the
**Foundry Toolkit trace viewer**.

Best practice (MAF): let the framework own instrumentation via
`configure_otel_providers()`. MAF then auto-instruments chat clients, agents,
and tool calls — no manual spans needed. We only set the OTLP endpoint.

The Foundry Toolkit collector listens on:
    gRPC  → http://localhost:4317   (used here)
    HTTP  → http://localhost:4318

Open the viewer first:  Command Palette → run command `ai-mlstudio.tracing.open`
(or "Foundry Toolkit: Open Tracing"), THEN start the app so spans have somewhere to go.
==============================================================================
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)

_CONFIGURED = False


def setup_tracing() -> None:
    """Configure OpenTelemetry → Foundry Toolkit. Safe to call more than once."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    if os.getenv("ENABLE_TRACING", "true").lower() not in ("1", "true", "yes"):
        logger.info("Tracing disabled (set ENABLE_TRACING=true to enable).")
        return

    # Point the OTLP exporter at the Foundry Toolkit gRPC collector.
    os.environ.setdefault("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")

    try:
        from agent_framework.observability import configure_otel_providers

        configure_otel_providers(
            # Capture prompts + completions so the trace viewer shows full content.
            enable_sensitive_data=True,
        )
        _CONFIGURED = True
        logger.info(
            "Tracing configured → %s",
            os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"),
        )
    except Exception as exc:  # pragma: no cover - non-fatal
        logger.warning("Tracing setup failed (continuing without traces): %s", exc)
