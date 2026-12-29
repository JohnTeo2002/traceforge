# TRACEFORGE

**Understand what happens beneath an AI request. Find the bottleneck. Explain the failure.**

TraceForge is a hands-on systems engineering project that is growing into a local-first observability platform for AI applications. It connects application-level request traces with the operating-system and network behaviour underneath them.

An agentic RAG request can be slow or fail for many different reasons: a model provider may respond slowly, a TCP connection may stall, a process may be waiting for I/O, or the machine may be under CPU or memory pressure. Looking only at application logs often tells you *what* failed, but not enough about *where* or *why*.

TraceForge aims to make those layers observable together.

> **Project status:** Early learning prototype. The current implemented milestone is a basic Python TCP client/server that sends a synthetic monitoring message over localhost. The integrated observability platform described below is the project direction, not a claim that all features are already implemented.

---

## The problem

Modern applications depend on several layers working together:

- **Application:** API handlers, agent steps, retrieval, database calls and model-provider requests.
- **Operating system:** processes, threads, CPU scheduling, memory and file descriptors.
- **Network:** DNS, TCP connections, ports, latency, timeouts and retransmissions.
- **Hardware:** CPU execution, caches and memory bandwidth; later, accelerator behaviour where relevant.

When a request becomes slow, these layers can interact. For example, a slow API request could be caused by a slow upstream dependency, a blocked worker, CPU contention, memory pressure or network delay. Without correlated evidence, engineers can mistake a symptom for its root cause.

TraceForge is intended to help engineers move from “the request was slow” to “this part of the request was slow, these system signals changed at the same time, and this is the likely bottleneck to investigate.”

## What TraceForge will do

The planned workflow is:

1. **Observe an application request.** Capture request-level timing and trace context from an instrumented service.
2. **Observe the host.** Collect relevant process and system measurements, such as CPU and memory usage.
3. **Observe network activity.** Inspect authorised local-lab connection metadata and timing, with packet-level diagnostics introduced as the project develops.
4. **Correlate evidence.** Associate application spans and system observations with a request and time window where reliable correlation is available.
5. **Investigate bottlenecks.** Present a timeline and supporting measurements so an engineer can narrow down whether to investigate application code, an upstream dependency, the OS or the network.

### Intended architecture

The diagram shows the target architecture. Components marked as planned are not yet implemented.

```mermaid
flowchart TB
    U[User / Test Client] --> APP[Instrumented AI Application]
    APP --> TRACE[Request traces and span timings]
    APP --> DEP[Dependencies: retrieval, database, model API]

    HOST[Host operating system] --> OS[Process, CPU and memory observations]
    NET[Local network stack] --> NETOBS[Connection and network observations]

    TRACE --> CORR[TraceForge correlation layer]
    OS --> CORR
    NETOBS --> CORR

    CORR --> STORE[Time-aligned observations]
    STORE --> UI[Investigation timeline and dashboard]

    classDef implemented fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef planned fill:#f1f5f9,stroke:#64748b,color:#334155
    class APP implemented
    class TRACE,DEP,HOST,OS,NET,NETOBS,CORR,STORE,UI planned
```

**Current implementation:** a basic TCP client/server exchange over `127.0.0.1`.

**Planned:** application tracing, host metrics, network diagnostics, correlation, persistence and a dashboard.

## Example: investigating a slow RAG request

Imagine an AI assistant takes 1.8 seconds to answer a question. A future TraceForge view could combine measurements like these:

| Component | Illustrative duration |
|---|---:|
| Embedding | 80 ms |
| Retrieval | 45 ms |
| Model-provider request | 1,600 ms |
| Output validation | 75 ms |
| **Total** | **1,800 ms** |

These are example values, not benchmark results from TraceForge.

A request timeline could help an engineer see that the model-provider span dominates this example. Host and network observations could then provide more context: Was the application waiting on the remote service? Was the local process CPU-bound? Were there connection errors or unusual delays?

The goal is not to label every slow request automatically. It is to provide evidence that helps an engineer form and test a diagnosis.

## Why this matters across industries

The same systems concepts apply wherever software depends on networked services and reliable execution.

| Industry | Example problem | How this kind of observability helps |
|---|---|---|
| **Banking and financial services** | Payment APIs, fraud services or internal platforms experience latency or dependency failures. | Help engineers investigate service delays, connection problems and host resource pressure. Correctness, auditability and access controls remain essential. |
| **AI and technology** | Agentic workflows, RAG pipelines and inference services have unpredictable latency. | Correlate model, retrieval and application spans with host and network observations. |
| **Cloud and platform engineering** | A service becomes slow under load or one dependency becomes unhealthy. | Investigate process behaviour, resource contention, connection handling and service dependencies. |
| **Telecommunications** | Networked services experience connection failures, packet loss or changing latency. | Support troubleshooting through connection and network-level evidence. |
| **E-commerce and logistics** | Checkout, inventory or fulfilment services depend on multiple APIs and databases. | Help trace a request across dependencies and narrow down where delays occur. |
| **Industrial and IoT systems** | Edge services communicate with devices over constrained or unreliable networks. | Provide a foundation for observing process health and communication behaviour. |

TraceForge is an educational prototype, not a certified monitoring, security, safety or trading system. It does not currently provide production-grade alerting, packet inspection or financial transaction monitoring.

## Engineering concepts explored

TraceForge is deliberately built from low-level concepts before introducing larger frameworks.

| Area | Concepts |
|---|---|
| **Networking** | TCP/IP, IPv4, ports, sockets, connection lifecycle, byte streams, message framing, DNS and timeouts |
| **Operating systems** | Processes, file descriptors, system calls, blocking I/O, threads, scheduling and virtual memory |
| **Concurrency** | Threads, synchronization, asynchronous I/O, race conditions and backpressure |
| **Observability** | Metrics, logs, traces, request correlation and latency distributions |
| **Performance** | Throughput, p50/p95 latency, CPU utilisation, memory usage and profiling |
| **Computer architecture** | Cache locality, memory hierarchy, CPU profiling and hardware-aware optimisation |
| **AI infrastructure** | RAG request tracing, retrieval latency, model-provider timing and inference dependencies |

## Learning and implementation roadmap

The project progresses through independently testable milestones:

- [x] Create a TCP listening server in Python.
- [x] Create a TCP client and establish a connection.
- [x] Send a synthetic monitoring message and receive it on the server.
- [ ] Define message framing so multiple monitoring events can be read reliably.
- [ ] Support multiple clients and investigate concurrency.
- [ ] Add host process and resource measurements.
- [ ] Add network diagnostics and controlled failure experiments.
- [ ] Instrument a sample AI/RAG service with distributed traces.
- [ ] Correlate request traces with host and network observations.
- [ ] Build an investigation dashboard and reproducible performance reports.
- [ ] Explore selected C++ and Linux profiling components.

Progress is evidence-driven: each milestone should include working behaviour, tests or observations, an explanation of the underlying mechanism, and documented limitations.

## Repository structure

```text
traceforge/
├── README.md
├── PROJECT_PROGRESS.md
├── phase0/
│   └── python-sockets/
│       ├── server.py
│       └── client.py
└── experiments/
    └── cpp-reference/
        └── main.cpp
```

The repository may grow as new milestones are implemented.

## Running the current TCP experiment

Requires Python 3.

**Terminal 1 — Start the server:**

```bash
python3 phase0/python-sockets/server.py
```

**Terminal 2 — Run the client:**

```bash
python3 phase0/python-sockets/client.py
```

The current experiment binds the server to `127.0.0.1:8080`, accepts one client, receives a small byte payload and prints the decoded message. It is a learning demonstration, not a multi-client monitoring service.

## Design principles

- **Understand before abstracting.** Start with sockets and OS primitives, then introduce frameworks when their value is clear.
- **Measure before optimising.** Report the workload, environment and measurement method; do not present illustrative numbers as results.
- **Correctness before throughput.** Handle partial reads, connection closure, timeouts and concurrency deliberately.
- **Local-first experiments.** Use localhost, synthetic measurements and systems you own or are authorised to test.
- **Explain trade-offs.** Document why an approach was selected, what it does not guarantee and what would change in production.

## Why build this?

The purpose of TraceForge is to develop the ability to reason across the full software execution path: from an application request, through operating-system and networking behaviour, down to CPU and memory performance.

It is both a practical learning project and a foundation for exploring the engineering behind reliable backend platforms and AI infrastructure.

**Build incrementally. Observe the system. Explain the evidence.**
