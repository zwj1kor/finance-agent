import os
import uuid
import logging
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

load_dotenv()
logger = logging.getLogger(__name__)

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "rbprj-100302")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "global")

# Required by ADK/GenAI when using Vertex AI.
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "true")
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", PROJECT_ID)
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", LOCATION)

from finagent import root_agent

APP_NAME = "finance_agent_app"
DEFAULT_USER_ID = "local_user"

session_service = InMemorySessionService()
runner = Runner(
    app_name=APP_NAME,
    agent=root_agent,
    session_service=session_service,
)

known_sessions: set[str] = set()


class AnalyzeRequest(BaseModel):
    message: str = Field(..., min_length=1)
    user_id: str = Field(default=DEFAULT_USER_ID)
    session_id: Optional[str] = None


class AnalyzeResponse(BaseModel):
    session_id: str
    output_text: str


async def ensure_session(user_id: str, session_id: str) -> None:
    if session_id in known_sessions:
        return
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=user_id,
        session_id=session_id,
    )
    known_sessions.add(session_id)


def extract_text(event: Any) -> List[str]:
    content = getattr(event, "content", None)
    if not content:
        return []
    parts = getattr(content, "parts", None) or []
    out: List[str] = []
    for p in parts:
        text = getattr(p, "text", None)
        if text:
            out.append(text)
    return out


app = FastAPI(
    title="Finance Agent API",
    version="1.0.0",
    description="Expose ADK finance agent via HTTP API",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOW_ORIGINS", "*").split(",")
    if origin.strip()
]

allowed_methods = [
    method.strip().upper()
    for method in os.getenv("CORS_ALLOW_METHODS", "GET,POST,OPTIONS").split(",")
    if method.strip()
]

allowed_headers = [
    header.strip()
    for header in os.getenv("CORS_ALLOW_HEADERS", "*").split(",")
    if header.strip()
]

trusted_hosts = [
    host.strip()
    for host in os.getenv("TRUSTED_HOSTS", "*").split(",")
    if host.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins or ["*"],
    allow_credentials=False,
    allow_methods=allowed_methods or ["GET", "POST", "OPTIONS"],
    allow_headers=allowed_headers or ["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=trusted_hosts or ["*"],
)


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(payload: AnalyzeRequest) -> AnalyzeResponse:
    session_id = payload.session_id or str(uuid.uuid4())
    try:
        await ensure_session(user_id=payload.user_id, session_id=session_id)

        message = types.Content(role="user", parts=[types.Part(text=payload.message)])
        events = runner.run_async(
            user_id=payload.user_id,
            session_id=session_id,
            new_message=message,
        )

        chunks: List[str] = []
        async for event in events:
            chunks.extend(extract_text(event))

        if not chunks:
            raise RuntimeError("Agent returned no text output.")

        return AnalyzeResponse(
            session_id=session_id,
            output_text="\n".join(chunks).strip(),
        )
    except Exception as exc:
        logger.exception("Unhandled error in /analyze")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8080"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, log_level="info")