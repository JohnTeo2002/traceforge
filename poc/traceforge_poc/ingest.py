from __future__ import annotations

import asyncio
import json
import logging
from typing import NoReturn

from pydantic import ValidationError

from .config import CLIENT_IDLE_TIMEOUT_SECONDS, MAX_MESSAGE_BYTES
from .models import TelemetryEvent
from .store import TelemetryStore

logger = logging.getLogger("traceforge.ingest")


class ProtocolError(ValueError):
    """Raised when a TCP telemetry frame violates the wire protocol."""


def decode_telemetry_line(
    line: bytes, max_message_bytes: int = MAX_MESSAGE_BYTES
) -> TelemetryEvent:
    """Decode exactly one newline-terminated, bounded JSON telemetry frame."""
    if not line.endswith(b"\n"):
        raise ProtocolError("incomplete frame: missing newline delimiter")
    payload = line[:-1]
    if len(payload) > max_message_bytes:
        raise ProtocolError(f"message exceeds {max_message_bytes} bytes")
    try:
        decoded = json.loads(payload)
        return TelemetryEvent.model_validate(decoded)
    except (json.JSONDecodeError, UnicodeDecodeError, ValidationError) as exc:
        raise ProtocolError(f"invalid telemetry event: {exc}") from exc


async def handle_client(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    store: TelemetryStore,
    max_message_bytes: int = MAX_MESSAGE_BYTES,
) -> None:
    """Handle many newline-delimited telemetry events on one TCP connection."""
    peer = writer.get_extra_info("peername")
    connection_id = f"{peer!r}:{id(writer)}"
    store.connection_opened(connection_id)
    logger.info("TCP agent connected: %s", peer)
    try:
        while True:
            try:
                line = await asyncio.wait_for(
                    reader.readline(), timeout=CLIENT_IDLE_TIMEOUT_SECONDS
                )
            except asyncio.TimeoutError:
                logger.warning("Closing idle telemetry connection: %s", peer)
                break
            except (ValueError, asyncio.LimitOverrunError):
                store.reject_event()
                logger.warning("Protocol error: frame exceeds stream limit from %s", peer)
                break

            if line == b"":
                break

            try:
                event = decode_telemetry_line(line, max_message_bytes)
            except ProtocolError as exc:
                store.reject_event()
                logger.warning("Protocol error from %s: %s", peer, exc)
                break

            store.add_event(event, connection_id)
    except ConnectionError:
        logger.info("Telemetry connection ended: %s", peer)
    finally:
        store.connection_closed(connection_id)
        writer.close()
        try:
            await writer.wait_closed()
        except (ConnectionError, OSError):
            pass
        logger.info("TCP agent disconnected: %s", peer)
