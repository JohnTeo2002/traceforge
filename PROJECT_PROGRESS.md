# Project Progress

## Resume-readiness checklist

- [ ] A Python monitoring agent collects real CPU and memory measurements.
- [ ] A network server receives measurements from multiple concurrent clients.
- [ ] The system captures useful application-level request latency and failure information.
- [ ] A synthetic FastAPI/RAG application is instrumented end-to-end.
- [ ] Automated tests cover normal behavior and selected failure scenarios.
- [ ] A reproducible benchmark reports throughput and p50/p95 latency.
- [ ] GitHub contains clear setup instructions, an architecture diagram, and a working demo.

## Phase 0: Python Sockets
- [x] `phase0/python-sockets/server.py`: Open a TCP listening socket on `127.0.0.1:8080` and accept a client connection.
- [x] `phase0/python-sockets/server.py`: Receive and display data from connected client

## Experiments
- [x] `experiments/cpp-reference/main.cpp`: POSIX C++ TCP listening server on `127.0.0.1:8080` with `SO_REUSEADDR` and error handling.
