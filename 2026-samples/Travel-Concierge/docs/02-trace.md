# Module 2 — Trace locally

> **Goal:** see exactly what the agents do — every model call, tool call, and
> delegation — using local tracing. **Foundry Toolkit features:** Tracing /
> Trace Viewer, Agent Inspector.

---

## 2.1 Concepts

**Tracing** records the steps of a run as **spans**. A *span* is a timed unit of
work (e.g. one model call or one tool call) with attributes (inputs, outputs,
latency). Spans nest to form a **trace** — the full tree for one request.

We use **OpenTelemetry (OTel)**, the open standard for telemetry. The key best
practice: **let MAF instrument itself**. Calling
`configure_otel_providers()` makes MAF emit spans for chat clients, agents, and
tool calls automatically — you do **not** hand-write spans. See
[`src/observability.py`](../src/observability.py).

The spans are exported over **OTLP** (OpenTelemetry Protocol) to the Foundry
Toolkit's local collector:

```mermaid
flowchart LR
    App["app.py + MAF<br/>auto-instrumented"] -->|OTLP gRPC :4317| Collector["Foundry Toolkit<br/>Trace Collector"]
    Collector --> Viewer["📊 Trace Viewer"]
```

For our multi-agent app, one request produces a nested trace like:

```mermaid
flowchart TD
    T["Trace: 'Plan a Tokyo trip'"] --> A["span: ConciergeAgent.run"]
    A --> A1["span: chat completion (command-a)"]
    A --> A2["span: tool ask_flight_specialist"]
    A2 --> A2a["span: FlightAgent.run"]
    A2a --> A2b["span: tool search_flights"]
    A --> A3["span: tool ask_hotel_specialist → HotelAgent → search_hotels"]
    A --> A4["span: tool ask_car_specialist → CarAgent → search_cars"]
```

---

## 2.2 Exercise: view a trace

1. Command Palette → **Foundry Toolkit: Open Tracing** (`ai-mlstudio.tracing.open`).
   This starts the local collector (gRPC on `:4317`) and opens the **Trace Viewer**.
   *(Visual alternative: open the **Foundry Toolkit** Activity Bar view and click
   the **Tracing** entry.)*
2. In another terminal, run a request:
   ```bash
   python app.py --cli
   # then ask: "Plan a weekend in Paris from SFO, boutique hotel, economy car."
   ```
3. Switch to the Trace Viewer. Expand the trace and confirm you can see the
   concierge delegating to all three specialists, each calling its tool.

> 💡 We set `enable_sensitive_data=True` in
> [`src/observability.py`](../src/observability.py) so the viewer shows the full
> prompts and completions. Turn this off for sensitive workloads.

---

## 2.3 Exercise: debug with the Agent Inspector

The **Agent Inspector** is an interactive test tool for hosted agents. This repo
ships the debug configs in [`.vscode/`](../.vscode/) that wire it up.

1. Make sure tracing is open (step 2.2).
2. Press **F5** → choose **Debug Local Agent/Workflow HTTP Server**.
   - This runs `app.py` under `agentdev` + `debugpy` on port `8088` and opens the Inspector.
3. Set a breakpoint in `ask_flight_specialist` in [`src/agents.py`](../src/agents.py).
4. Send a flight request from the Inspector and watch execution pause at your breakpoint.

```mermaid
flowchart LR
    Inspector["🔬 Agent Inspector"] -->|POST /responses| Host["agentdev host (:8088)"]
    Host -->|debugpy :5679| Debugger["VS Code Debugger"]
    Host -->|OTel spans| Viewer["📊 Trace Viewer"]
```

➡️ **Next:** [Module 3 — Evaluate locally](03-evaluate.md)
