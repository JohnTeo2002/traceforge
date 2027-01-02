from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from traceforge_poc.config import MAX_MESSAGE_BYTES
from traceforge_poc.ingest import ProtocolError, decode_telemetry_line


def valid_event() -> dict:
    return {
        "type": "host_metrics",
        "schema_version": 1,
        "agent_id": "test-agent",
        "hostname": "test-host",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "sequence": 1,
        "cpu_percent": 15.5,
        "memory_percent": 42.0,
        "memory_used_mb": 512.0,
        "memory_total_mb": 8192.0,
        "process_count": 120,
        "network_bytes_sent": 1234,
        "network_bytes_received": 5678,
    }


def test_decodes_valid_newline_delimited_event() -> None:
    line = json.dumps(valid_event()).encode() + b"\n"
    event = decode_telemetry_line(line)
    assert event.agent_id == "test-agent"
    assert event.cpu_percent == 15.5


def test_rejects_frame_without_newline() -> None:
    line = json.dumps(valid_event()).encode()
    with pytest.raises(ProtocolError, match="missing newline"):
        decode_telemetry_line(line)


def test_rejects_oversized_frame() -> None:
    line = b"{" + (b" " * MAX_MESSAGE_BYTES) + b"}\n"
    with pytest.raises(ProtocolError, match="exceeds"):
        decode_telemetry_line(line)


def test_rejects_invalid_event_fields() -> None:
    event = valid_event()
    event["cpu_percent"] = 101
    line = json.dumps(event).encode() + b"\n"
    with pytest.raises(ProtocolError, match="invalid telemetry"):
        decode_telemetry_line(line)
