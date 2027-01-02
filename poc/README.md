# TRACEFORGE — AI Systems Flight Recorder (POC)

**See what your AI application is doing. Inspect the host. Follow the request.**

TRACEFORGE is a local-first proof of concept for investigating AI application performance. It combines a real TCP telemetry ingestion service, a host metrics agent, and a browser dashboard. It also includes a simulated RAG request so you can inspect request-stage timing before integrating a real application.

> **Status:** Runnable local POC. The TCP collector, host agent, live dashboard, bounded newline-delimited JSON protocol, in-memory telemetry store, and synthetic RAG trace are implemented. This is not a production monitoring or security product.

## What problem does it demonstrate?

An AI request can be slow because of retrieval, model-provider latency, CPU contention, memory pressure, or network behaviour. Application logs alone may not show the full picture. TRACEFORGE demonstrates how host telemetry and request-level spans can be viewed together to help an engineer narrow down what to investigate.

## What you can do now

- Stream real local CPU, memory, process-count, and network-counter samples to the collector over TCP.
- View live telemetry in a browser dashboard.
- See agent connectivity and collector connection counts.
- Trigger a synthetic RAG request with separate validation, retrieval, reranking, generation, and guardrail spans.
- Inspect a bounded newline-delimited JSON TCP protocol with a 16 KiB maximum frame size.
- Run automated protocol, store, and API tests.

The RAG simulation uses timed local stages. It does **not** call an external LLM or measure a real model provider. The host agent reports machine-wide counters; it does not attribute CPU or network usage to an individual RAG request.

## Architecture

```mermaid
flowchart LR
    AGENT[Host metrics agent\npsutil] -->|TCP · JSONL| COLLECTOR[Async TCP collector\nframe limit + validation]
    COLLECTOR --> STORE[Bounded in-memory store]
    APP[FastAPI dashboard/API] --> STORE
    BROWSER[Browser dashboard] -->|HTTP polling| APP
    BUTTON[RAG simulation] --> APP
    APP --> STORE
```

The TCP collector uses Python `asyncio` streams. Each connection is handled independently by an asynchronous handler; this supports multiple connected agents without creating one operating-system thread per agent. The `readline()` boundary is an application protocol choice: TCP itself remains a byte stream. See the [Python asyncio streams documentation](https://docs.python.org/3/library/asyncio-stream.html).

## Quick start (macOS / Linux)

Requires Python 3.11 or newer.

### 1. Create an environment and install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Start the dashboard and TCP collector

From the repository root:

```bash
uvicorn traceforge_poc.api:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. The browser dashboard is available even before an agent connects.

### 3. Start the host metrics agent

In a second terminal, activate the same virtual environment and run:

```bash
python -m traceforge_poc.agent --host 127.0.0.1 --port 9100 --interval 1
```

Within a few seconds, CPU and memory cards and the telemetry chart should populate. Stop the agent with `Ctrl+C`.

### 4. Generate a synthetic RAG trace

Click **Run RAG simulation** in the dashboard. A trace appears with individual timings for request validation, hybrid retrieval, reranking, simulated generation, and output guardrails.

No external API keys or model services are required.

## TCP telemetry protocol

The agent keeps one TCP connection open and sends one UTF-8 JSON object per line. The newline (`\\n`) terminates each event. The collector validates each event and rejects frames larger than 16,384 bytes (excluding the newline). An incomplete final frame is rejected when the peer closes the connection.

Example event (values are illustrative):

```json
{
  "type": "host_metrics",
  "schema_version": 1,
  "agent_id": "macbook-demo-abc123",
  "hostname": "developer-machine",
  "timestamp": "2027-01-02T00:00:00+00:00",
  "sequence": 12,
  "cpu_percent": 18.2,
  "memory_percent": 61.4,
  "memory_used_mb": 8192.0,
  "memory_total_mb": 16384.0,
  "process_count": 240,
  "network_bytes_sent": 123456,
  "network_bytes_received": 654321
}
```

## Configuration

The defaults bind services to loopback only:

| Environment variable | Default | Purpose |
|---|---:|---|
| `TRACEFORGE_HTTP_HOST` | `127.0.0.1` | Dashboard bind address |
| `TRACEFORGE_HTTP_PORT` | `8000` | Dashboard port |
| `TRACEFORGE_INGEST_HOST` | `127.0.0.1` | TCP collector bind address |
| `TRACEFORGE_INGEST_PORT` | `9100` | TCP telemetry port |
| `TRACEFORGE_MAX_MESSAGE_BYTES` | `16384` | Maximum JSON frame payload |
| `TRACEFORGE_TELEMETRY_RETENTION` | `300` | Number of retained telemetry samples |
| `TRACEFORGE_TRACE_RETENTION` | `50` | Number of retained traces |
| `TRACEFORGE_AGENT_STALE_SECONDS` | `8` | Agent freshness threshold |
| `TRACEFORGE_CLIENT_IDLE_TIMEOUT_SECONDS` | `20` | Idle agent connection timeout |

## API endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Browser dashboard |
| `GET` | `/api/health` | Service health and collector address |
| `GET` | `/api/state` | Current agents, samples, traces, and counters |
| `POST` | `/api/demo/rag` | Run the local synthetic RAG trace |
| `GET` | `/docs` | Interactive API documentation |

## Tests

```bash
pytest -q
```

The tests cover telemetry validation, newline framing, oversize rejection, in-memory state, dashboard/API startup, and synthetic trace creation.

## Project limitations and next steps

- **Local prototype:** Both services bind to `127.0.0.1` by default. Do not expose this POC to untrusted networks.
- **No authentication or TLS:** The collector trusts local senders. Do not send sensitive or production telemetry.
- **In-memory only:** Restarting the API clears retained samples and traces. There is no durable database.
- **Host-wide metrics:** Samples describe the machine, not a specific process or request.
- **Synthetic RAG:** Stage delays are simulated, not measurements from a real LLM or retrieval system.
- **Single process:** Run one API/collector process. The in-memory store is not shared across multiple workers.
- **No alerting or anomaly detection:** The dashboard visualizes measurements but does not make automated root-cause claims.

Potential next steps are persistent storage, per-process metrics, real OpenTelemetry instrumentation, request-to-host correlation, network diagnostics, load testing, and controlled fault experiments.

## Repository structure

```text
traceforge-poc/
├── traceforge_poc/
│   ├── api.py          # FastAPI dashboard/API and TCP collector lifecycle
│   ├── agent.py        # Local host metrics agent
│   ├── config.py       # Runtime configuration
│   ├── ingest.py       # Bounded TCP JSONL protocol and client handler
│   ├── models.py       # Telemetry validation schema
│   ├── store.py        # Bounded in-memory state
│   └── static/         # Browser dashboard
├── tests/
├── requirements.txt
└── README.md
```

**Build incrementally. Observe the system. Explain the evidence.**
