# Module 1 — Create the multi-agent app

> **Goal:** understand the multi-agent design and run the Travel Concierge
> locally. **Foundry Toolkit features in this module:** Model Catalog, Model
> Playground, "View Code".

---

## 1.1 Concepts

An **agent** is an LLM given an instruction (its role) plus **tools** (functions
it may call). The **Microsoft Agent Framework (MAF)** runs the tool-calling loop
for you: it sends the user message + tool schemas to the model, executes any
tool the model asks for, feeds results back, and repeats until the model
produces a final answer.

Our app is a **multi-agent** system using a **coordinator-with-specialists**
pattern:

```mermaid
flowchart TD
    C["🧭 ConciergeAgent (coordinator)"]
    C -->|ask_flight_specialist| F["✈️ FlightAgent → search_flights"]
    C -->|ask_hotel_specialist| H["🏨 HotelAgent → search_hotels"]
    C -->|ask_car_specialist| R["🚗 CarAgent → search_cars"]
```

The coordinator's *tools* are the specialists themselves. Each specialist is a
full agent with one focused tool. This keeps each prompt small and tool calls
reliable, and makes every delegation visible when tracing (Module 2).

The code:
- [`src/chat_client.py`](../src/chat_client.py) — builds the MAF client for **Cohere `command-a`** on Foundry.
- [`src/tools.py`](../src/tools.py) — the `@tool` functions, backed by JSON in [`data/`](../data/).
- [`src/agents.py`](../src/agents.py) — the three specialists and the concierge.
- [`app.py`](../app.py) — entrypoint (HTTP server by default; `--cli` for chat).

---

## 1.2 Exercise: deploy the model

The Foundry Toolkit lets you deploy a model **visually** from its Activity Bar
view, or via the Command Palette.

**Visual approach (recommended):**
1. Click the **Foundry Toolkit** icon in the VS Code Activity Bar (left sidebar).
2. Expand **Catalog → Models**, then browse/search for **Cohere command-a**.
3. Click the model and choose **Deploy**. Select your Foundry project and name
   the deployment `command-a`.
4. When it finishes, the deployment shows under **My Models**. Right-click it →
   **Copy Endpoint** for the target URI, and open it to read the key. Paste both
   into your `.env` (see the [README](../README.md#2-configure-your-environment)).

**Command Palette approach:**
- **Foundry Toolkit: Show model catalog** (`ai-mlstudio.models`) — browse models.
- **Foundry Toolkit: Trigger Foundry Model Deployment**
  (`ai-mlstudio.triggerFoundryModelDeployment`) — deploy the selected model.

> 💡 **Why Cohere command-a?** It is a strong **tool-calling** model — important
> here because every agent relies on calling tools correctly.

---

## 1.3 Exercise: try the model in the Playground

The **Model Playground** lets you chat with a model before writing any code.

1. Command Palette → **Foundry Toolkit: Open Model Playground** (`ai-mlstudio.modelPlayground`).
   *(Or right-click your deployed model in the Activity Bar → **Load in Playground**.)*
2. Select your `command-a` deployment and ask: *"List 3 things to do in Tokyo."*
3. Click **View Code** to see the exact SDK snippet — note it matches the
   `OpenAIChatClient(base_url=..., model_id=...)` pattern in
   [`src/chat_client.py`](../src/chat_client.py).

---

## 1.4 Run it

```bash
cd 2026-samples/Travel-Concierge
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # fill in your values

python app.py --cli
```

Try: *"Plan a 5-night Tokyo trip from Seattle, 4-star hotel under $250/night, and a compact automatic car."*

You should get a structured plan with **✈️ Flights**, **🏨 Hotel**, **🚗 Car Rental**, and **💰 Estimated Total**.

➡️ **Next:** [Module 2 — Trace locally](02-trace.md)
