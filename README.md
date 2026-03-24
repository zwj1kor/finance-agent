# Finance Research Agent - Workflow

This project exposes a FastAPI service with two agent workflows:

1. **Finance analysis workflow** (`/analyze`) using **Google ADK** multi-agent orchestration.
2. **Research report workflow** (`/research`) using a **LangGraph** pipeline.

## Project Structure

- `main.py` – API entry point, routing, session handling, Vertex AI client setup
- `finagent.py` – ADK finance agent hierarchy and tool-enabled sub-agents
- `researchagent.py` – LangGraph planner→research→analysis→writer→critic workflow
- `openapi.yaml` – API Gateway mapping for deployed Cloud Run backend
- `Dockerfile` – container build and runtime configuration

## High-Level Workflow

### 1) App startup

On startup (`main.py`):

- Loads environment variables using `python-dotenv`
- Configures Vertex AI settings (`GOOGLE_GENAI_USE_VERTEXAI`, project, location)
- Initializes:
  - ADK `Runner` with `root_agent` from `finagent.py`
  - In-memory session service (`InMemorySessionService`)
  - Cached LangGraph workflow from `researchagent.py`
- Injects a shared text-generation function into `researchagent.py` via `set_text_generator()`

---

### 2) `/analyze` endpoint workflow (ADK Finance Agent)

Input: `message`, optional `user_id`, optional `session_id`

Flow:

1. API ensures a session exists (or creates a new UUID session).
2. Request message is converted into ADK content (`types.Content`).
3. `Runner.run_async()` sends the message to `root_agent`.
4. `root_agent` can use:
   - Google Search tool agent
   - URL context tool agent
   - Sub-agent `data_analyser` (which also has search/url tools)
5. Streaming agent events are collected.
6. Text chunks are extracted and joined into final response.

Output:

- `session_id`
- `output_text` (combined final text)
- `chunks` (raw streamed text parts)

---

### 3) `/research` endpoint workflow (LangGraph)

Input: `query`

Flow (sequential graph in `researchagent.py`):

1. **Planner agent** – breaks query into 4–6 tasks
2. **Research agent** – generates research notes/evidence bullets
3. **Analysis agent** – extracts patterns, insights, implications
4. **Writer agent** – drafts structured report
5. **Critic agent** – polishes and returns final report

Each node uses the shared `generate_text()` function from `main.py`, which calls Vertex AI model generation.

Output:

- `report` (final polished report)

---

## API Endpoints

- `GET /health` → service status
- `POST /research` → run LangGraph research workflow
- `POST /analyze` → run ADK finance analysis workflow

## Request Examples

### Analyze

```json
{
  "message": "Analyze Apple financial health for the last 3 years",
  "user_id": "demo_user",
  "session_id": "optional-session-id"
}
```

### Research

```json
{
  "query": "NVIDIA revenue growth drivers and risks in 2026"
}
```

## Environment Variables

Set these in `.env` (or environment):

- `GOOGLE_CLOUD_PROJECT` (required for Vertex)
- `GOOGLE_CLOUD_LOCATION` (default: `global`)
- `VERTEX_MODEL` (default: `gemini-2.5-pro`)
- `CORS_ALLOW_ORIGINS` (default: `*`)
- `PORT` (default: `8080`)

## Run Locally

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Start server:

```bash
python main.py
```

Server runs on `http://0.0.0.0:8080` by default.

## Run with Docker

```bash
docker build -t finance-research-agent .
docker run -p 8080:8080 --env-file .env finance-research-agent
```

## Deployment Notes

- `openapi.yaml` is configured for Google API Gateway.
- Backend target points to a Cloud Run service.
- Paths `/health`, `/research`, and `/analyze` are routed to the backend with CORS options.

## Summary

This service combines:

- **Tool-augmented ADK agent orchestration** for finance analysis (`/analyze`)
- **Deterministic LangGraph multi-step report generation** for research (`/research`)

Both workflows use Vertex AI text generation under a FastAPI API surface.
