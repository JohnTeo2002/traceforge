from __future__ import annotations

from datetime import datetime, timezone

from traceforge_poc.models import TelemetryEvent
from traceforge_poc.store import TelemetryStore


def test_store_tracks_latest_agent_sample_and_counters() -> None:
    store = TelemetryStore()
    store.connection_opened("connection-1")
    event = TelemetryEvent(
        type="host_metrics",
        agent_id="agent-1",
        hostname="machine-1",
        timestamp=datetime.now(timezone.utc),
        sequence=0,
        cpu_percent=22,
        memory_percent=40,
        memory_used_mb=400,
        memory_total_mb=1000,
        process_count=50,
        network_bytes_sent=100,
        network_bytes_received=200,
    )
    store.add_event(event, "connection-1")
    state = store.snapshot()
    assert state["stats"]["accepted_events"] == 1
    assert state["stats"]["active_tcp_connections"] == 1
    assert state["agents"][0]["agent_id"] == "agent-1"
    assert state["agents"][0]["latest"]["cpu_percent"] == 22
    store.connection_closed("connection-1")
    assert store.snapshot()["stats"]["active_tcp_connections"] == 0
