# 🌍 Travel Concierge — Multi-Agent Workshop

A hands-on workshop that builds a **multi-agent travel concierge** with the
**Microsoft Agent Framework (MAF)**, powered by the **Cohere `command-a`** model
on **Microsoft Foundry**, and takes it through the full developer lifecycle:

> **create → trace locally → evaluate locally → add a custom evaluator → optimize → deploy to Foundry**

It is designed to be run inside **VS Code** with the **Foundry Toolkit** (formerly
"AI Toolkit", or *AITK*) extension installed.

---

## 📖 Concepts & terminology (read this first)

If you are new to agents, these are the terms used throughout the workshop.

| Term | What it means here |
|------|--------------------|
| **Agent** | An LLM (large language model) given an *instruction* (its role/system prompt) and a set of *tools* it can call. It decides, on its own, when to call a tool and how to combine the results into an answer. |
| **Microsoft Agent Framework (MAF)** | Microsoft's open-source SDK for building agents and multi-agent workflows in Python/.NET. Imported in Python as `agent_framework`. It handles the model calls, tool-calling loop, and observability. |
| **Tool** | A normal Python function the agent is allowed to call (e.g. `search_flights`). Decorated with `@tool`, MAF auto-generates the JSON schema the model needs to call it. |
| **Multi-agent system** | More than one agent cooperating. Here a **coordinator** agent delegates to three **specialist** agents. |
| **Model** | The LLM that powers each agent. We use **Cohere `command-a`**, a strong tool-calling model, deployed on Foundry. |
| **Microsoft Foundry** | Microsoft's platform for deploying models and hosting agents in the cloud (formerly *Azure AI Foundry*). |
| **Foundry Toolkit** | The VS Code extension that gives you a Model Catalog, Playground, **Agent Inspector**, a local **trace viewer**, and evaluation tooling. |
| **Tracing** | Recording each step the agent takes (model calls, tool calls, latency) as **spans** using **OpenTelemetry (OTel)**, so you can see *why* the agent did what it did. |
| **OpenTelemetry (OTel)** | An open standard for emitting telemetry (traces/metrics/logs). MAF emits OTel spans automatically. |
| **Evaluation (eval)** | Scoring the agent's responses against a test dataset using metrics (e.g. *did it follow the task?*). We use the **Azure AI Evaluation SDK** (`azure-ai-evaluation`). |
| **Evaluator** | A scorer. *Built-in* evaluators (e.g. `TaskAdherenceEvaluator`) ship with the SDK; *custom* evaluators are ones you write. |
| **Agent runner** | A script that replays a test dataset through your agent to collect its responses, which are then fed to the evaluators. |
| **Optimization** | Improving the agent — here, refining the concierge's instructions based on what the evaluation revealed, then re-evaluating to confirm the gain. |
| **Hosting adapter** | `agent-framework-foundry-hosting` wraps the agent in an HTTP server that speaks Foundry's protocol, so the **same code** runs locally and when deployed. |
| **Hosted agent** | An agent deployed and run by Foundry as a managed container. |

---

## 🏗️ Architecture

The concierge is a **coordinator-with-specialists** pattern. The coordinator
("Voyager") never searches anything itself — it *delegates* to specialists by
calling them as tools, then assembles one coherent trip plan.

```mermaid
flowchart TD
    User([👤 Traveler]) -->|trip request| Concierge

    subgraph Coordinator
        Concierge["🧭 ConciergeAgent<br/>(Voyager)<br/>model: Cohere command-a"]
    end

    Concierge -->|ask_flight_specialist| Flight["✈️ FlightAgent"]
    Concierge -->|ask_hotel_specialist| Hotel["🏨 HotelAgent"]
    Concierge -->|ask_car_specialist| Car["🚗 CarAgent"]

    Flight -->|search_flights| FlightsDB[("flights.json")]
    Hotel -->|search_hotels| HotelsDB[("hotels.json")]
    Car -->|search_cars| CarsDB[("cars.json")]

    Flight -.recommendation.-> Concierge
    Hotel -.recommendation.-> Concierge
    Car -.recommendation.-> Concierge

    Concierge -->|assembled trip plan| User
```

**Why this shape?**
- Each specialist has a narrow job and its own tool, which keeps prompts small and tool-calling reliable.
- Delegation is *explicit* (the coordinator calls a tool per specialist), so every hop shows up clearly in traces and is easy to evaluate.

### How a single request flows

```mermaid
sequenceDiagram
    participant U as 👤 Traveler
    participant C as 🧭 ConciergeAgent
    participant F as ✈️ FlightAgent
    participant H as 🏨 HotelAgent
    participant R as 🚗 CarAgent

    U->>C: "5-night Tokyo trip from Seattle, 4★ hotel, compact car"
    C->>F: ask_flight_specialist("SEA→NRT, non-stop, ...")
    F->>F: search_flights(origin=SEA, destination=NRT)
    F-->>C: "AtlasAir AC101, non-stop, $845"
    C->>H: ask_hotel_specialist("Tokyo, 4★, < $250/night")
    H->>H: search_hotels(city=Tokyo, min_stars=4)
    H-->>C: "Shinjuku Garden Hotel, $185/night"
    C->>R: ask_car_specialist("Tokyo, compact, automatic")
    R->>R: search_cars(city=Tokyo, category=compact)
    R-->>C: "Toyota Yaris, $48/day"
    C-->>U: 📋 Assembled trip plan (flights + hotel + car + total)
```

---

## 🔁 The developer lifecycle

This workshop walks the complete loop. Each stage maps to a module under
[`docs/`](docs/) and to scripts in this folder.

```mermaid
flowchart LR
    A["1 Create<br/>multi-agent app"] --> B["2 Trace<br/>locally"]
    B --> C["3 Evaluate<br/>locally"]
    C --> D["4 Custom<br/>evaluator"]
    D --> E["5 Optimize<br/>(1 round)"]
    E --> C
    E --> F["6 Deploy<br/>to Foundry"]
```

| Stage | Module | Key files |
|-------|--------|-----------|
| 1. Create the agents | [docs/01-create.md](docs/01-create.md) | [`src/`](src/), [`app.py`](app.py) |
| 2. Trace locally | [docs/02-trace.md](docs/02-trace.md) | [`src/observability.py`](src/observability.py) |
| 3. Evaluate locally | [docs/03-evaluate.md](docs/03-evaluate.md) | `eval/run_agent.py`, `eval/evaluate.py` |
| 4. Add a custom evaluator | [docs/04-custom-evaluator.md](docs/04-custom-evaluator.md) | `eval/custom_evaluators.py` |
| 5. Optimize | [docs/05-optimize.md](docs/05-optimize.md) | `src/agents.py` (instructions) |
| 6. Deploy to Foundry | [docs/06-deploy.md](docs/06-deploy.md) | `Dockerfile`, `agent.yaml` |

---

## 📂 Project layout

```text
Travel-Concierge/
├── app.py                  # Entry point. Default = HTTP server (hosting adapter); --cli for chat
├── src/
│   ├── chat_client.py      # Builds the MAF client for Cohere command-a on Foundry
│   ├── tools.py            # @tool functions: search_flights / search_hotels / search_cars
│   ├── agents.py           # Specialists + the Concierge coordinator
│   └── observability.py    # OpenTelemetry → Foundry Toolkit trace viewer
├── data/                   # Local "backends" the tools read from
│   ├── flights.json
│   ├── hotels.json
│   └── cars.json
├── eval/                   # (added in modules 3-4) local evaluation
├── docs/                   # Step-by-step workshop modules
├── .vscode/                # Debug configs for the Agent Inspector
├── requirements.txt
└── .env.example            # Copy to .env and fill in your Foundry values
```

---

## ✅ Prerequisites

- **Python 3.10+**
- **VS Code** with the **Foundry Toolkit** extension installed
- A **Microsoft Foundry** project with **Cohere `command-a`** deployed
  *(deploy it from the Foundry Toolkit Model Catalog — see below)*

---

## 🚀 Getting started

### 1. Deploy the model

You can deploy **Cohere `command-a`** either from the UI or the Command Palette.

**Visual approach (recommended):**
1. Click the **Foundry Toolkit** icon in the VS Code Activity Bar (left sidebar).
2. In the **Catalog → Models** view, browse or search for **Cohere command-a**.
3. Click the model, then choose **Deploy** (this runs *Trigger Foundry Model
   Deployment* under the hood). Pick your Foundry project and confirm.
4. Once deployed, the model appears under **My Models**. Right-click it →
   **Copy Endpoint** to grab the target URI, and open its details for the key.

**Command Palette approach:**
- **Foundry Toolkit: Show model catalog** (`ai-mlstudio.models`) — browse models.
- **Foundry Toolkit: Trigger Foundry Model Deployment**
  (`ai-mlstudio.triggerFoundryModelDeployment`) — deploy a chosen model.

### 2. Configure your environment

```bash
cd 2026-samples/Travel-Concierge
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # then edit .env with your values
```

Fill in `.env`:

```ini
MODEL_ENDPOINT=https://<your-resource>.services.ai.azure.com/openai/v1
MODEL_API_KEY=<your-deployment-key>     # leave empty to use keyless Entra ID auth
MODEL_DEPLOYMENT_NAME=command-a
```

> **Why `MODEL_*` and not `FOUNDRY_*`?** Foundry reserves every variable starting
> with `FOUNDRY_` or `AGENT_` and injects them at runtime. We use non-reserved
> names so local config never collides with platform values.

### 3. Run it

**Interactive chat (CLI):**

```bash
python app.py --cli
```

**As a hosted-style HTTP server** (the same path Foundry uses in production, and
what the Agent Inspector connects to):

```bash
python app.py            # serves on http://localhost:8088/responses
```

---

## 🔍 Local debugging with the Agent Inspector

This repo ships VS Code debug configs in [`.vscode/`](.vscode/). To debug:

1. Run **Foundry Toolkit: Open Tracing** (`ai-mlstudio.tracing.open`) to start the local trace collector.
2. Press **F5** → choose **Debug Local Agent/Workflow HTTP Server**. This starts the agent under `agentdev` + `debugpy` and opens the **Agent Inspector**.
3. Send a request in the Inspector and watch the spans appear in the trace viewer.

```mermaid
flowchart LR
    Inspector["🔬 Agent Inspector<br/>(Foundry Toolkit)"] -->|POST /responses| Server["agentdev host<br/>app.py on :8088"]
    Server -->|OTel spans| Viewer["📊 Trace Viewer<br/>localhost:4317"]
```

---

## 🧭 Where to go next

Start with **[docs/01-create.md](docs/01-create.md)** and follow the modules in
order. Each one is short, explains the concept, and ends with a runnable command.

---

## 🔐 A note on safety

- The datasets in [`data/`](data/) are fictional samples for the workshop.
- Never commit your real `.env` (it is git-ignored).
- For production, prefer **keyless (Microsoft Entra ID)** auth over API keys.
