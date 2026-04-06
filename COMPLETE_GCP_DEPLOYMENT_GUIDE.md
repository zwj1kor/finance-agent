# Finance Agent on GCP: Complete Deployment and Access Guide

## 1) What is deployed and how it is accessed

This project deploys a FastAPI service on Cloud Run and exposes it through API Gateway.

Current runtime architecture in this repository:

1. Client calls API Gateway endpoint.
2. API Gateway routes the request to Cloud Run backend.
3. Cloud Run runs FastAPI (`main.py`) and invokes the ADK agent graph (`finagent.py`).
4. ADK uses Vertex AI Gemini model (`gemini-2.5-pro`) for orchestration and reasoning.
5. During reasoning, the agent can call web retrieval tools:
   - `GoogleSearchTool()`
   - `url_context` (URL context retrieval)
6. Agent response is returned from Cloud Run through API Gateway back to the client.

---

## 2) Exactly how the model is accessed

### Model configured in code

In `finagent.py`, all agents are configured with:

- `model='gemini-2.5-pro'`

This means the LLM behind the finance agent and sub-agents is Gemini 2.5 Pro.

### Vertex AI mode enabled in runtime

In `main.py`, the application explicitly sets:

- `GOOGLE_GENAI_USE_VERTEXAI=true`
- `GOOGLE_CLOUD_PROJECT=<project id>`
- `GOOGLE_CLOUD_LOCATION=<location>`

These environment values make ADK/GenAI use Vertex AI routing instead of direct API-key mode.

### Authentication path

In Cloud Run, the app uses Application Default Credentials (ADC) from the attached Cloud Run service account.

So model calls are authorized by IAM permissions on that service account, not by hardcoded keys in source code.

---

## 3) On what basis the model is selected

The model selection is code-driven:

- Every `LlmAgent` in `finagent.py` specifies `gemini-2.5-pro`.

If you want a different model later, change the `model` field in those `LlmAgent(...)` definitions and redeploy.

---

## 4) How Google Search and URL context are accessed

The finance agent graph defines dedicated tool agents:

1. `Finance_agent_google_search_agent`
   - Tool: `GoogleSearchTool()`
2. `Finance_agent_url_context_agent`
   - Tool: `url_context`
3. `Data_Analyser_google_search_agent`
   - Tool: `GoogleSearchTool()`
4. `Data_Analyser_url_context_agent`
   - Tool: `url_context`

These are wrapped and exposed to parent agents through `agent_tool.AgentTool(...)`.

So the retrieval chain is:

1. User asks a finance question.
2. Root finance agent reasons on the request.
3. Agent decides whether to call search/url tools.
4. Tool output is returned to the agent.
5. Agent composes final answer (and can pass through sub-agent `data_analyser`).

Important note: tool invocation is model-driven. The LLM decides when to call tools based on instructions and query context.

---

## 5) API contract and entrypoints

### FastAPI endpoints (Cloud Run backend)

Defined in `main.py`:

- `GET /health`
- `POST /analyze`

`POST /analyze` request body:

```json
{
  "message": "Analyze Apple latest financial performance",
  "user_id": "user-1",
  "session_id": "optional-session-id"
}
```

Response body:

```json
{
  "session_id": "generated-or-provided-session-id",
  "output_text": "...agent analysis..."
}
```

### API Gateway front door

Defined in `openapi.yaml`:

- Gateway host: `finance-research-agent-bnwb9717.uc.gateway.dev`
- Backend Cloud Run address: `https://research-agent-api-914025621211.us-central1.run.app`
- Forwarded paths:
  - `/health`
  - `/analyze`

---

## 6) End-to-end deployment pipeline on GCP

This is the recommended complete pipeline for this repository.

### Step 1: Enable required services

- Artifact Registry API
- Cloud Run API
- API Gateway API
- Service Management API
- Service Control API
- Vertex AI API
- Cloud Build API

### Step 2: Build and push image to Artifact Registry

```bash
gcloud builds submit --tag REGION-docker.pkg.dev/PROJECT_ID/REPO_NAME/finance-agent:TAG
```

### Step 3: Deploy Cloud Run service

```bash
gcloud run deploy research-agent-api \
  --image REGION-docker.pkg.dev/PROJECT_ID/REPO_NAME/finance-agent:TAG \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars GOOGLE_CLOUD_PROJECT=PROJECT_ID,GOOGLE_CLOUD_LOCATION=global,GOOGLE_GENAI_USE_VERTEXAI=true
```

### Step 4: Grant IAM to Cloud Run service account

Minimum practical permissions:

- Vertex AI user/invoker permissions to call Gemini model endpoints
- Logging write permissions

If tools or architecture evolve, add only least-privilege roles required.

### Step 5: Create API Gateway API config

```bash
gcloud api-gateway apis create finance-agent-api --project PROJECT_ID

gcloud api-gateway api-configs create finance-agent-config-v1 \
  --api=finance-agent-api \
  --openapi-spec=openapi.yaml \
  --project=PROJECT_ID
```

### Step 6: Create Gateway

```bash
gcloud api-gateway gateways create finance-research-agent \
  --api=finance-agent-api \
  --api-config=finance-agent-config-v1 \
  --location=us-central1 \
  --project=PROJECT_ID
```

### Step 7: Test through Gateway URL

```bash
curl -X POST "https://YOUR_GATEWAY_HOST/analyze" \
  -H "Content-Type: application/json" \
  -d '{"message":"Analyze Tesla financial health"}'
```

---

## 7) Runtime sequence (request lifecycle)

```mermaid
sequenceDiagram
  participant C as Client
  participant G as API Gateway
  participant R as Cloud Run FastAPI
  participant A as ADK Root Agent
  participant V as Vertex AI Gemini 2.5 Pro
  participant T as Search/URL Tools

  C->>G: POST /analyze
  G->>R: Forward request
  R->>A: runner.run_async(...)
  A->>V: LLM reasoning request
  V-->>A: Tool call decision
  A->>T: GoogleSearchTool / url_context
  T-->>A: Retrieved web context
  A->>V: Synthesis prompt with evidence
  V-->>A: Final analysis text
  A-->>R: Response chunks/events
  R-->>G: JSON response
  G-->>C: JSON response
```

---

## 8) Security and production hardening checklist

1. Prefer authenticated Cloud Run and secured Gateway where possible.
2. Restrict CORS origins in env vars (`CORS_ALLOW_ORIGINS`) from `*` to trusted origins.
3. Restrict trusted hosts (`TRUSTED_HOSTS`) in production.
4. Use a dedicated least-privilege service account for Cloud Run.
5. Enable audit logs and monitor Vertex AI usage and latency.
6. Add request/response size limits and timeout policies if needed.
7. Consider replacing in-memory sessions with durable store (Redis/Firestore) for multi-instance continuity.

---

## 9) Operations and troubleshooting

### If `/analyze` returns 500

Check Cloud Run logs first:

- Missing IAM for Vertex AI access
- Invalid project/location env vars
- Tool retrieval errors from web context calls
- Empty model output (guarded by runtime in `main.py`)

### If API Gateway returns backend errors

Validate:

- `x-google-backend.address` points to active Cloud Run URL
- Paths in `openapi.yaml` match backend routes exactly (`/health`, `/analyze`)
- Latest API config deployed to gateway

### If model calls fail

Validate:

- Vertex AI API is enabled
- Cloud Run service account has correct roles
- `GOOGLE_GENAI_USE_VERTEXAI=true`
- Correct project/location values

---

## 10) Source of truth in this repository

- Agent graph, model names, and tools: `finagent.py`
- HTTP API server and ADK runner wiring: `main.py`
- Containerization and runtime command: `Dockerfile`
- API Gateway routing config: `openapi.yaml`
- Python dependencies: `requirements.txt`

This guide is aligned with the current code in this repository and can be used as the deployment and architecture explanation section in your complete documentation.
