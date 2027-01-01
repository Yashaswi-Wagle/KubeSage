# KubeSage Progress

## Environment
- Windows 11 Home, i5-1235U, 8 GB RAM, NVMe SSD
- Docker 29.5.2 (storage moved to D:), about 3.6 GiB available to it
- Python 3.14.5, Git 2.56.0, kubectl 1.34.1, Minikube 1.39.0

## Decisions
- Keep it lean: start with one service
- Use a separate `kubesage` cluster on Kubernetes 1.34

## Status
- [x] Phase 0: environment check
- [x] Phase 1: repository setup
- [x] Phase 2: FastAPI service
- [x] Phase 3: Docker image (now kubesage-catalog:0.3)
- [x] Phase 4: Kubernetes (Deployment, Service, HPA)
  - HPA test: CPU reached 339% of request, replicas went 2 -> 5
- [x] Phase 5: Locust load testing (all traffic patterns run once)
- [x] Phase 6: monitoring (Prometheus, kube-state-metrics, Grafana dashboard)
- [x] Phase 7: data export and preprocessing
- [x] Phase 8: forecasting (XGBoost and baselines) and offline anomaly detection
- [x] Phase 9: dry-run scaling
- [x] Phase 10: real scaling with HPA fallback, compared with HPA
- [ ] Phase 11: deep learning
- [ ] Phase 12: diagnosis and self-healing
- [ ] Phase 13: MLOps
- [ ] Phase 14: testing, CI/CD, failure injection (unit tests started)
- [ ] Phase 15: benchmarking and documentation (README written)

Result so far: no clear advantage over an HPA with the same scale-down wait.

## Open items
- Killed controller or laptop crash leaves the HPA deleted
- Overload can look like falling traffic to the forecast
- Random load shape fails if DURATION is not a multiple of 30
- export_data.py picks the longest busy period, not the latest
- Repeat the comparison runs; test unseen traffic
- Save the Grafana dashboard JSON
- Phase 10 interview questions

## Learn these
- [ ] Write a Deployment YAML myself (replicas, selector, labels, probes, resources)
- [ ] Write a Dockerfile myself (FROM, WORKDIR, COPY, RUN, CMD)
- [ ] Docker commands: build, run, ps, logs, stop
- [ ] kubectl commands: apply, get, describe, logs, delete