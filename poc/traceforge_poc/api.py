from __future__ import annotations

import asyncio
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import INGEST_HOST, INGEST_PORT, MAX_MESSAGE_BYTES
from .ingest import handle_client
from .store import TelemetryStore

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    store: TelemetryStore = app.state.store
    server = await asyncio.start_server(
        lambda reader, writer: handle_client(
            reader, writer, store, app.state.max_message_bytes
        ),
        host=app.state.ingest_host,
        port=app.state.ingest_port,
        limit=app.state.max_message_bytes + 2,
        backlog=100,
    )
    app.state.tcp_server = server
    sockets = server.sockets or []
    app.state.actual_ingest_port = sockets[0].getsockname()[1] if sockets else app.state.ingest_port
    yield
    server.close()
    await server.wait_closed()


def create_app(
    *,
    ingest_host: str = INGEST_HOST,
    ingest_port: int = INGEST_PORT,
    max_message_bytes: int = MAX_MESSAGE_BYTES,
) -> FastAPI:
    app = FastAPI(
        title="TRACEFORGE",
        version="0.1.0",
        description="Local-first observability POC for AI application infrastructure.",
        lifespan=lifespan,
    )
    app.state.store = TelemetryStore()
    app.state.ingest_host = ingest_host
    app.state.ingest_port = ingest_port
    app.state.max_message_bytes = max_message_bytes
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    async def dashboard() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/health")
    async def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "service": "traceforge",
            "tcp_ingest_host": app.state.ingest_host,
            "tcp_ingest_port": app.state.actual_ingest_port,
        }

    @app.get("/api/state")
    async def state() -> dict[str, Any]:
        snapshot = app.state.store.snapshot()
        snapshot["ingest"] = {
            "host": app.state.ingest_host,
            "port": app.state.actual_ingest_port,
            "max_message_bytes": app.state.max_message_bytes,
        }
        return snapshot

    @app.post("/api/demo/rag")
    async def run_rag_demo() -> dict[str, Any]:
        """Run a deterministic local simulation; no external LLM is called."""
        trace_id = str(uuid.uuid4())
        stages = [
            ("request_validation", "Request validation", 28),
            ("retrieval", "Hybrid retrieval", 92),
            ("reranking", "Reranking", 54),
            ("generation", "LLM generation (simulated)", 260),
            ("output_guardrails", "Output guardrails", 46),
        ]
        started_at = datetime.now(timezone.utc)
        overall_start = time.perf_counter()
        spans: list[dict[str, Any]] = []
        for name, label, delay_ms in stages:
            span_start = time.perf_counter()
            await asyncio.sleep(delay_ms / 1000)
            duration_ms = (time.perf_counter() - span_start) * 1000
            spans.append(
                {
                    "name": name,
                    "label": label,
                    "duration_ms": round(duration_ms, 2),
                    "status": "ok",
                }
            )
        total_ms = (time.perf_counter() - overall_start) * 1000
        trace = {
            "trace_id": trace_id,
            "name": "POST /demo/rag",
            "started_at": started_at.isoformat(),
            "duration_ms": round(total_ms, 2),
            "status": "ok",
            "simulated": True,
            "spans": spans,
        }
        app.state.store.add_trace(trace)
        return trace

    return app


app = create_app()
