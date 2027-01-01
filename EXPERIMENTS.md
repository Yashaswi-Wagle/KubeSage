\# Experiments



\## 1. Locust practice run (2026-12-26)

\- Setup: 10 users, ramp-up 2/s, 1 s pause, /products and /work (3:1)

\- Path: Locust in Docker -> port-forward -> one Pod

\- Results (at 1000 requests): 10 RPS, 0 failures, median 14 ms, p95 51 ms, p99 3100 ms

\- Note: practice only, not a benchmark. Cause of slow p99 unknown.


## 2. Locust with HPA (2026-12-27)
- Setup: 30 users, ramp-up 2/s, 4 min, /products and /work?iterations=100000 (3:1), NodePort
- Results: 6876 requests, 0 failures, 28.8 RPS, median 8 ms, p95 29 ms, p99 60 ms
- HPA: replicas 1 -> 3, highest CPU seen 114% (target 50%)
- Note: single run. Load too light to stress latency.

## 3. Spike test with HPA (2026-12-27)
- Setup: 100 users, ramp-up 50/s, 3 min, same endpoints
- Results: 17172 requests, 0 failures, 96.86 RPS, median 12 ms, p95 200 ms, p99 530 ms
- HPA: replicas 1 -> 3 -> 5 (max), highest CPU seen 311% (target 50%)
- Note: single run. Cause of higher latency not yet isolated.

## 4. Spike test with 5 Pods already running (2026-12-28)
- Setup: same spike as experiment 3, HPA removed, 5 replicas
- Results: 17650 requests, 0 failures, 99.16 RPS, median 7 ms, p95 29 ms, p99 58 ms
- Compared with experiment 3: p95 200 -> 29 ms, p99 530 -> 58 ms
- Note: single run each. Best case, because the spike time was known.

## 5. Periodic load with HPA (2026-12-28)
- Setup: 10-80 users, 120 s wave, 6 min, start at 1 replica
- Results: 15944 requests, 0 failures, 44.26 RPS, median 7 ms, p95 71 ms, p99 270 ms
- HPA: replicas 1 -> 4 -> 5 (max); stayed at 5 during later troughs
- Note: single run.

## 6. Bursty load with HPA (2026-12-28)
- Setup: 10 users with 15 s bursts of 100 every 90 s
- Results: 8720 requests, 0 failures, 26.26 RPS, median 8 ms, p95 64 ms, p99 150 ms
- HPA: replicas 1 -> 2, added about 20-30 s after start (estimate), likely after first burst
- Note: stopped early at about 5.5 of 6 min. Single run.

## 7. Random load with HPA (2026-12-28)
- Setup: 5-80 users, new level every 30 s, seed 42, 6 min, start at 1 replica
- Results: 12369 requests, 0 failures, 34.33 RPS, median 6 ms, p95 26 ms, p99 78 ms
- HPA: replicas 1 -> 2 -> 3
- Note: single run.


## Experiment 8: Forecasting traffic 30 seconds ahead

Data: one periodic run (341 usable rows, 69 test) and one random run (187 usable rows, 38 test).
Split: first 80% train, last 20% test. MAE in requests per second.

| Method | Periodic | Random |
|---|---|---|
| Persistence | 26.70 | 15.56 |
| Moving average (6 rows) | 33.26 | 14.04 |
| Seasonal (one 120 s cycle back) | 2.39 | 13.60 |
| XGBoost | 2.49 | 14.58 |

Findings: XGBoost did not beat the seasonal baseline. All methods were poor on random traffic.
Limits: single runs, small test sets, run edges not trimmed, random run cut short by a 4-minute data gap.

## Experiment 9: Forecasting on bursty traffic

Data: one 30-minute bursty run (340 usable rows, 68 test), with the startup probe added.
Load test: 44,576 requests, 0 failures, p95 61 ms, p99 160 ms.
MAE: persistence 25.50, moving average 27.29, seasonal 25.54, XGBoost 10.71.

Findings: XGBoost clearly beat all baselines on this run. New pods failed early startup
checks but were not restarted.
Limits: single run, small test set, run edges not trimmed, fixed random seed.


## Experiment 10: Trimmed forecasting and anomaly detection

First and last 12 rows (60 s) removed from each run. Replaces the numbers in experiments 8 and 9.

| Method (MAE, requests/s) | Periodic | Random | Bursty |
|---|---|---|---|
| Persistence | 29.28 | 11.96 | 29.56 |
| Moving average | 34.79 | 13.23 | 29.65 |
| Seasonal | 0.36 | 20.96 | 29.49 |
| XGBoost | 0.38 | 24.31 | 10.77 |
| Test rows | 64 | 33 | 64 |

Anomaly detection (random run): z-score > 3 flagged 8 rows, Isolation Forest
(contamination 0.03) flagged 6, with 4 in both. Peak p95 was about 47 ms.
Limits: single runs, small random test set, no labelled faults, so accuracy is unknown.

## Experiment 11: Corrected forecasting

Fixes two errors in experiments 8 to 10:
- Data leakage: the last 6 training rows used answers from the test period.
- Wrong seasonal lag for bursty traffic (it repeats every 90 s, not 120 s).

First and last 60 s trimmed. MAE in requests per second, lower is better.

| Method | Periodic | Random | Bursty |
|---|---|---|---|
| Persistence | 29.28 | 11.96 | 29.11 |
| Moving average | 34.79 | 13.23 | 29.24 |
| Seasonal | 0.36 | n/a (no cycle) | 0.52 |
| XGBoost | 0.38 | 25.06 | 0.40 |
| Test rows | 64 | 33 | 65 |

Findings:
- Periodic and bursty: XGBoost and the seasonal baseline are practically equal.
- Random: XGBoost was much worse than persistence.
- The earlier claim that XGBoost clearly wins on bursty traffic was wrong.

Limits: one run per pattern, small test sets, synthetic repeating traffic.
Anomaly detection (experiment 10) was fitted and checked on the same data, with no labelled faults.
> Forecasting numbers superseded by experiment 11.

## Experiment 12: Dry-run scaling on live periodic traffic

XGBoost forecast 30 s ahead, 20 requests/s per pod (estimate), limits 1 to 5 pods.
Scale up at once; scale down only after 60 s (highest of the last 12 suggestions).

Over about 4 minutes: raw suggestions changed 13 times, smoothed suggestions 5 times.
Smoothed suggestion after warm-up: 3 to 4 pods. HPA held 5 pods.
Limits: dry run only, one run, model trained on the same traffic pattern.

## Experiment 13: Capacity of one pod

One pod, HPA removed, 90 s per step. Pass rule: p95 under 100 ms and no failures.

| Users | 40 | 50 | 60 | 70 | 80 | 100 |
|---|---|---|---|---|---|---|
| Requests/s | 38.7 | 47.8 | 56.3 | 59.7 | 72.7 | 85.9 |
| p95 (ms) | 69 | 82 | 160 | 240 | 290 | 340 |

No failures at any step. Chosen value: 35 requests/s per pod.
Limits: one run per step, one request mix. The dry run (experiment 12) used 20.

## Experiment 14: Pod startup time

Scaled from 1 to 5 pods with no traffic. Time from pod creation to Ready for the 4 new pods:
11, 14, 15, 16 seconds.

Decision: keep the 30 s forecast horizon.
Limits: one trial, image already on the node, no load.

## Experiment 15: Forecast scaler vs HPA (first comparison)

10-minute periodic load, started from 1 pod, preStop 5 s in both.

| | Forecast scaler | HPA |
|---|---|---|
| Requests | 26,860 | 24,671 |
| Failures | 0 | 0 |
| p95 / p99 (ms) | 22 / 62 | 360 / 1300 |
| Max (ms) | 1,072 | 23,385 |
| Average pods | 2.31 | 2.43 |

An earlier scaler run without preStop: 36 failures, p95 190 ms, p99 1100 ms.

Limits: one run each. The HPA run had an unexplained 23 s request, and its pod average
uses an estimated end time. The model was trained on the same traffic pattern.
These results do not yet show that the scaler is better than HPA.

## Experiment 16: Scaler vs HPA, clean run pair

10-minute periodic load, laptop otherwise idle, live.py warm-up bug fixed.

| | Forecast scaler | HPA (default) |
|---|---|---|
| Requests | 26,866 | 26,904 |
| Failures | 0 | 0 |
| p95 / p99 (ms) | 21 / 51 | 22 / 51 |
| Average pods | 2.55 | 3.53 |

Result: similar latency with about 28% fewer pods.
Limits: one clean pair. Earlier runs varied (other work was running, and a warm-up bug).
HPA scale-down wait is 300 s versus 60 s for the scaler, so the saving cannot yet be
credited to forecasting. The model was trained on the same traffic pattern.

## Experiment 17: Fair HPA comparison (60 s scale-down wait)

Same 10-minute periodic load. HPA scale-down stabilization set to 60 s.
HPA: 26,838 requests, 0 failures, p95 21 ms, p99 58 ms, 2.45 average pods.
Scaler (experiment 16): p95 21 ms, p99 51 ms, 2.55 average pods.

Conclusion: with matching 60 s scale-down waits, the forecast scaler showed no clear
advantage (2.55 vs 2.45 average pods, p95 21 ms for both). One run each.

> Superseded by experiment 17. The HPA comparison here was not like-for-like.

## Experiment 18: Safety handback test (31 Dec 2026)

5-minute periodic load with live.py and controller.py running. Goal: check that the
forecast takes over only when fresh and that the HPA returns when forecasts stop.
This is not a comparison with the HPA.

| | Run A (12-reading wait) | Run B (60 s time-based wait) |
|---|---|---|
| Requests | 14,488 | 12,628 |
| Failures | 0 | 0 |
| p95 / p99 (ms) | 81 / 470 | 560 / 1600 |
| Max (ms) | 1,496 | 16,439 |

Handback worked in both runs (14:42:40 and 14:56:17).

Problem seen in run B:
- Around 14:51-14:52 the original pod failed liveness and readiness checks (timeouts),
  about a minute after a second pod was created. It did not restart. Traffic dropped.
- Forecasts made from 14:52:55 to 14:53:15 were 14-25 rps, but traffic 30 s later was
  39-69 rps. Likely reason: the seasonal input (90 s earlier) came from the disturbed cycle.
- Cause of the stall is not proven. CPU shortage is a guess.
- Just after the handback, the HPA scaled to 4 pods, then back to 1.

Limits: one run each. The expiry of old values during an idle gap was tested with fake
data only, not on the cluster.

## Experiment 19: Run 2 results (added after review, not reported earlier)

Raw output: results/scaler_run2.txt, results/hpa_run2.txt, results/pod_averages.txt.

| | Forecast scaler | HPA (300 s wait) |
|---|---|---|
| Requests | 22,908 | 25,869 |
| Failures | 0 | 0 |
| p95 / p99 (ms) | 780 / 2100 | 180 / 1000 |
| Average pods | 1.87 | 4.44 |

The forecast scaler was clearly worse in this pair.
Why it is not in the headline: live.py had a warm-up bug (idle zeros fed into the
model gave far too low forecasts), and the laptop was also in use. Experiment 16
repeated the pair after the fix.

Also: the raw output of experiment 15 was not saved, so its figures cannot be checked.
