\# Experiments



\## 1. Locust practice run (2026-12-26)

\- Setup: 10 users, ramp-up 2/s, 1 s pause, /products and /work (3:1)

\- Path: Locust in Docker -> port-forward -> one Pod

\- Results (at 1000 requests): 10 RPS, 0 failures, median 14 ms, p95 51 ms, p99 3100 ms

\- Note: practice only, not a benchmark. Cause of slow p99 unknown.

