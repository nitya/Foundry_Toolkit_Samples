# Module 6 — Deploy to Foundry

> **Goal:** package the local agent as a **hosted agent** and deploy it to
> Microsoft Foundry so it runs in the cloud behind an OpenAI-compatible
> endpoint. **Foundry Toolkit / Foundry features:** hosting adapter, container
> build, `agent.yaml`, hosted-agent runtime.

---

## 6.1 Concepts

So far the concierge has run on your machine. **Deploying** moves it to Foundry,
which runs your container and exposes it as a managed **hosted agent**.

| Term | Meaning |
|------|---------|
| **Hosted agent** | An agent whose code Foundry runs for you inside a container. It scales, gets a managed identity, and serves a stable endpoint. |
| **Hosting adapter** | `agent-framework-foundry-hosting`. Its `ResponsesHostServer(agent).run()` wraps your MAF agent in an OpenAI-compatible `/responses` HTTP server on port `8088`. This is exactly what [`app.py`](../app.py) runs with no flags. |
| **`agent.yaml`** | The manifest Foundry reads: agent name, the protocol it serves (`responses`), and the environment variables it needs. See [`agent.yaml`](../agent.yaml). |
| **ACR** | Azure Container Registry — where your built image is pushed so Foundry can pull and run it. |
| **Managed identity** | The hosted agent's own Entra ID identity. In production prefer **keyless** auth (leave `MODEL_API_KEY` unset) so the agent uses its identity instead of a static key. |

```mermaid
flowchart LR
    Code["app.py + src/ + data/<br/>(MAF agent)"] --> Img["Container image<br/>(Dockerfile)"]
    Img --> ACR[("Azure Container<br/>Registry")]
    ACR --> Foundry["Microsoft Foundry<br/>hosted-agent runtime"]
    Manifest["agent.yaml"] --> Foundry
    Foundry --> EP["/responses endpoint<br/>(scaled + monitored)"]
```

> 🔑 **Why it just works:** the *same* entrypoint you ran locally
> (`python app.py` → `ResponsesHostServer`) is the container's `CMD`. Local and
> cloud run identical code — no separate "production" path to maintain.

---

## 6.2 Exercise: build the container

The [`Dockerfile`](../Dockerfile) is already written. Foundry hosted agents run
on **Linux AMD64**, so always build for that platform.

```bash
cd 2026-samples/Travel-Concierge
docker build --platform linux/amd64 -t travel-concierge .
```

Smoke-test it locally before deploying:

```bash
docker run --rm -p 8088:8088 --env-file .env travel-concierge
# In another terminal, send a request to http://localhost:8088/responses
```

> 💡 No local Docker? You can build in the cloud with **ACR Tasks**
> (`az acr build --platform linux/amd64 ...`). The Foundry deploy workflow can
> pick this for you (see 6.4).

---

## 6.3 Exercise: review the manifest

Open [`agent.yaml`](../agent.yaml) and confirm:

- `name: travel-concierge` — lowercase, hyphenated (underscores are **invalid**).
- `template.kind: hosted` and a `responses` protocol entry.
- `environment_variables` lists `MODEL_ENDPOINT`, `MODEL_API_KEY`,
  `MODEL_DEPLOYMENT_NAME` — and **nothing reserved** (no `FOUNDRY_*`, `AGENT_*`,
  `PORT`, `OTEL_EXPORTER_OTLP_ENDPOINT`, or
  `APPLICATIONINSIGHTS_CONNECTION_STRING`; Foundry injects those automatically).

> ⚠️ Environment variables are baked into the agent payload and are hard to
> change after deployment. Get them right here.

---

## 6.4 Exercise: deploy the hosted agent

Deployment has several moving parts (image build → push to ACR → create/update
the agent → RBAC → smoke test). The reliable way is to let the **Foundry deploy
workflow** orchestrate all of it rather than running each command by hand.

**Recommended — ask Copilot (microsoft-foundry skill):**

> "Deploy this Travel Concierge hosted agent to my Foundry project."

The workflow will:
1. Scan the project and detect it's a Python hosted agent.
2. Confirm the environment variables with you (from `agent.yaml` / your `.env`).
3. Build the image for `linux/amd64` and push it to ACR (cloud build by default).
4. Create/update the agent from `agent.yaml`.
5. Set up the managed-identity RBAC and run an invocation smoke test.

**Visual — Foundry Toolkit Activity Bar:**
- Open the **Foundry Toolkit** view, expand **Agents**, and use the deploy
  action on your agent definition to push it to a selected Foundry project.

> 🔐 **Production tip:** leave `MODEL_API_KEY` unset in the deployed agent so it
> authenticates to the model with its **managed identity** (keyless). The code in
> [`src/chat_client.py`](../src/chat_client.py) already falls back to
> `DefaultAzureCredential` when no key is present.

---

## 6.5 Exercise: verify the deployment

1. After deploy, open the agent in the **Foundry portal** (or the Toolkit's
   **Agents** view) and confirm its status is running.
2. Send a request through the **Playground** for the deployed agent:
   *"Plan a 3-day Tokyo trip from SEA with a 4-star hotel and an SUV."*
3. Confirm the response covers **flight + hotel + car** — the same behavior you
   validated locally and measured in Modules 3–5.

> 📊 **Close the loop:** point your evaluation suite (Module 3) at the deployed
> endpoint, or use **Foundry Toolkit: Submit Evaluation to Microsoft Foundry** to
> run the same eval in the cloud. Continuous evaluation keeps quality honest as
> you iterate.

---

## 🎉 You're done

You've taken a multi-agent app through the full Foundry lifecycle:

1. **Create** — multi-agent design with MAF + Cohere command-a.
2. **Trace** — local OpenTelemetry traces + Agent Inspector.
3. **Evaluate** — agent runner + `evaluate()` with built-in evaluators.
4. **Custom evaluator** — a domain metric for trip completeness.
5. **Optimize** — one measured improvement round.
6. **Deploy** — a hosted agent on Microsoft Foundry.

➡️ Back to the [README](../README.md).
