from __future__ import annotations

from fastapi.testclient import TestClient

from traceforge_poc.api import create_app


def test_health_and_dashboard_routes() -> None:
    app = create_app(ingest_port=0)
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        assert health.json()["tcp_ingest_port"] > 0
        page = client.get("/")
        assert page.status_code == 200
        assert "Flight Recorder" in page.text
        state = client.get("/api/state")
        assert state.status_code == 200
        assert state.json()["stats"]["accepted_events"] == 0


def test_rag_simulation_creates_trace() -> None:
    app = create_app(ingest_port=0)
    with TestClient(app) as client:
        response = client.post("/api/demo/rag")
        assert response.status_code == 200
        trace = response.json()
        assert trace["simulated"] is True
        assert len(trace["spans"]) == 5
        assert trace["duration_ms"] > 0
        state = client.get("/api/state").json()
        assert state["stats"]["retained_traces"] == 1


def test_tcp_agent_can_stream_telemetry_into_dashboard() -> None:
    import json
    import socket
    import time
    from datetime import datetime, timezone

    app = create_app(ingest_port=0)
    with TestClient(app) as client:
        port = client.get("/api/health").json()["tcp_ingest_port"]
        event = {
            "type": "host_metrics",
            "schema_version": 1,
            "agent_id": "integration-agent",
            "hostname": "test-machine",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "sequence": 1,
            "cpu_percent": 17.5,
            "memory_percent": 31.0,
            "memory_used_mb": 512.0,
            "memory_total_mb": 2048.0,
            "process_count": 42,
            "network_bytes_sent": 1000,
            "network_bytes_received": 2000,
        }
        with socket.create_connection(("127.0.0.1", port), timeout=2) as sock:
            sock.sendall(json.dumps(event).encode() + b"\n")
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                state = client.get("/api/state").json()
                if state["stats"]["accepted_events"] == 1:
                    break
                time.sleep(0.02)
        assert state["stats"]["accepted_events"] == 1
        assert state["agents"][0]["latest"]["cpu_percent"] == 17.5
        assert state["agents"][0]["hostname"] == "test-machine"


def test_collector_accepts_multiple_simultaneous_agents() -> None:
    import json
    import socket
    import time
    from datetime import datetime, timezone

    app = create_app(ingest_port=0)
    with TestClient(app) as client:
        port = client.get("/api/health").json()["tcp_ingest_port"]
        sockets = [socket.create_connection(("127.0.0.1", port), timeout=2) for _ in range(2)]
        try:
            for index, sock in enumerate(sockets):
                event = {
                    "type": "host_metrics",
                    "schema_version": 1,
                    "agent_id": f"parallel-agent-{index}",
                    "hostname": f"machine-{index}",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "sequence": 1,
                    "cpu_percent": 10 + index,
                    "memory_percent": 30,
                    "memory_used_mb": 300,
                    "memory_total_mb": 1000,
                    "process_count": 20,
                    "network_bytes_sent": 100,
                    "network_bytes_received": 200,
                }
                sock.sendall(json.dumps(event).encode() + b"\n")
            deadline = time.monotonic() + 2
            state = client.get("/api/state").json()
            while time.monotonic() < deadline:
                state = client.get("/api/state").json()
                if state["stats"]["accepted_events"] == 2:
                    break
                time.sleep(0.02)
            assert state["stats"]["accepted_events"] == 2
            assert state["stats"]["active_tcp_connections"] == 2
            assert {agent["agent_id"] for agent in state["agents"]} == {
                "parallel-agent-0", "parallel-agent-1"
            }
        finally:
            for sock in sockets:
                sock.close()
