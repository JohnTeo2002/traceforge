from __future__ import annotations

import argparse
import asyncio
import json
import logging
import socket
import time
import uuid
from datetime import datetime, timezone
from typing import Any

import psutil

logger = logging.getLogger("traceforge.agent")


def collect_metrics(agent_id: str, sequence: int) -> dict[str, Any]:
    memory = psutil.virtual_memory()
    network = psutil.net_io_counters()
    return {
        "type": "host_metrics",
        "schema_version": 1,
        "agent_id": agent_id,
        "hostname": socket.gethostname(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "sequence": sequence,
        "cpu_percent": psutil.cpu_percent(interval=None),
        "memory_percent": memory.percent,
        "memory_used_mb": round(memory.used / (1024 * 1024), 2),
        "memory_total_mb": round(memory.total / (1024 * 1024), 2),
        "process_count": len(psutil.pids()),
        "network_bytes_sent": network.bytes_sent,
        "network_bytes_received": network.bytes_recv,
    }


async def run_agent(host: str, port: int, interval: float, agent_id: str) -> None:
    sequence = 0
    psutil.cpu_percent(interval=None)  # Prime the non-blocking CPU sampler.
    logger.info("Agent %s reporting to %s:%s every %.1fs", agent_id, host, port, interval)

    while True:
        writer: asyncio.StreamWriter | None = None
        try:
            reader, writer = await asyncio.open_connection(host, port)
            del reader  # The POC protocol is one-way: agent -> collector.
            logger.info("Connected to TRACEFORGE TCP collector")
            while True:
                event = collect_metrics(agent_id, sequence)
                payload = json.dumps(event, separators=(",", ":")).encode("utf-8") + b"\n"
                writer.write(payload)
                await asyncio.wait_for(writer.drain(), timeout=5)
                sequence += 1
                if sequence == 1 or sequence % 10 == 0:
                    logger.info("Sent telemetry sample %s (CPU %.1f%%, memory %.1f%%)", sequence, event["cpu_percent"], event["memory_percent"])
                await asyncio.sleep(interval)
        except asyncio.CancelledError:
            raise
        except (OSError, asyncio.TimeoutError, ConnectionError) as exc:
            logger.warning("Collector unavailable (%s); retrying in 2 seconds", exc)
            await asyncio.sleep(2)
        finally:
            if writer is not None:
                writer.close()
                try:
                    await writer.wait_closed()
                except (ConnectionError, OSError):
                    pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Send local host telemetry to TRACEFORGE over TCP.")
    parser.add_argument("--host", default="127.0.0.1", help="Collector host (default: localhost)")
    parser.add_argument("--port", type=int, default=9100, help="Collector TCP port")
    parser.add_argument("--interval", type=float, default=1.0, help="Sampling interval in seconds")
    parser.add_argument("--agent-id", default=f"{socket.gethostname()}-{uuid.uuid4().hex[:6]}")
    args = parser.parse_args()
    if args.interval < 0.2:
        parser.error("--interval must be at least 0.2 seconds")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        asyncio.run(run_agent(args.host, args.port, args.interval, args.agent_id))
    except KeyboardInterrupt:
        logger.info("Agent stopped")


if __name__ == "__main__":
    main()
