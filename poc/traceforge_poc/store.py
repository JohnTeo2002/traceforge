from __future__ import annotations

import threading
import time
from collections import deque
from datetime import datetime, timezone
from typing import Any

from .config import AGENT_STALE_SECONDS, TELEMETRY_RETENTION, TRACE_RETENTION
from .models import TelemetryEvent


class TelemetryStore:
    """Bounded, in-memory store for the single-process demonstration."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._samples: deque[dict[str, Any]] = deque(maxlen=TELEMETRY_RETENTION)
        self._traces: deque[dict[str, Any]] = deque(maxlen=TRACE_RETENTION)
        self._agents: dict[str, dict[str, Any]] = {}
        self._connections: set[str] = set()
        self._accepted_events = 0
        self._rejected_events = 0

    def connection_opened(self, connection_id: str) -> None:
        with self._lock:
            self._connections.add(connection_id)

    def connection_closed(self, connection_id: str) -> None:
        with self._lock:
            self._connections.discard(connection_id)
            for agent in self._agents.values():
                agent["connection_ids"].discard(connection_id)
                agent["connected"] = bool(agent["connection_ids"])

    def add_event(self, event: TelemetryEvent, connection_id: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        item = event.model_dump(mode="json")
        item["received_at"] = now
        with self._lock:
            self._accepted_events += 1
            self._samples.append(item)
            agent = self._agents.setdefault(
                event.agent_id,
                {"agent_id": event.agent_id, "hostname": event.hostname, "connection_ids": set()},
            )
            agent["hostname"] = event.hostname
            agent["latest"] = item
            agent["last_seen"] = now
            agent["connection_ids"].add(connection_id)
            agent["connected"] = True

    def reject_event(self) -> None:
        with self._lock:
            self._rejected_events += 1

    def add_trace(self, trace: dict[str, Any]) -> None:
        with self._lock:
            self._traces.appendleft(trace)

    def snapshot(self) -> dict[str, Any]:
        now = time.time()
        with self._lock:
            agents = []
            for item in self._agents.values():
                latest = item.get("latest")
                last_seen = item.get("last_seen")
                age = None
                if last_seen:
                    parsed = datetime.fromisoformat(last_seen).timestamp()
                    age = max(0.0, now - parsed)
                agents.append(
                    {
                        "agent_id": item["agent_id"],
                        "hostname": item["hostname"],
                        "connected": bool(item["connection_ids"]) and (age or 0) <= AGENT_STALE_SECONDS,
                        "last_seen": last_seen,
                        "age_seconds": round(age, 2) if age is not None else None,
                        "latest": latest,
                    }
                )
            agents.sort(key=lambda agent: agent["agent_id"])
            return {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "agents": agents,
                "samples": list(self._samples),
                "traces": list(self._traces),
                "stats": {
                    "active_tcp_connections": len(self._connections),
                    "accepted_events": self._accepted_events,
                    "rejected_events": self._rejected_events,
                    "retained_samples": len(self._samples),
                    "retained_traces": len(self._traces),
                },
            }
