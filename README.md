# TraceForge

Learn OS, networking and performance engineering by building an AI observability platform.

A systems programming project built from the ground up, starting with raw TCP socket fundamentals.

## Structure

- `phase0/python-sockets/server.py` — Minimal Python TCP listening server on `127.0.0.1:8080`.
- `experiments/cpp-reference/main.cpp` — Reference C++ POSIX TCP listening server on `127.0.0.1:8080`.
- `PROJECT_PROGRESS.md` — Milestone and phase tracking.

## Running

### Phase 0 (Python)

```bash
python3 phase0/python-sockets/server.py
```

### C++ Reference

```bash
clang++ -std=c++17 -Wall -Wextra -Werror experiments/cpp-reference/main.cpp -o /tmp/traceforge-server && /tmp/traceforge-server
```
