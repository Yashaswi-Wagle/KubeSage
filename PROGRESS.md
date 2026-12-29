# KubeSage Progress

## Environment
- Windows 11 Home, i5-1235U, 8 GB RAM, NVMe SSD
- Docker 29.5.2 (storage moved to D:), about 3.6 GiB available to it
- Python 3.14.5, Git 2.56.0, kubectl 1.34.1, Minikube 1.39.0

## Decisions
- Keep it lean: start with one service
- Use a separate `kubesage` cluster on Kubernetes 1.34

## Status
## Status
- [x] Phase 0: environment check
- [x] Phase 1: repository setup
- [x] Phase 2: FastAPI service with 4 tests
- [x] Phase 3: Docker image kubesage-catalog:0.1 builds and runs
- [x] Phase 4: Kubernetes (Deployment, Service, HPA)
  - HPA test: CPU reached 339% of request, replicas went 2 -> 5
- [x] Phase 5: Locust load testing (all traffic patterns run once)
  - Later: repeat runs before drawing conclusions
- [x] Phase 6: Monitoring (Prometheus, kube-state-metrics, Grafana dashboard)

  ## Learn these
- [ ] Write a Deployment YAML myself (replicas, selector, labels, probes, resources)
- [ ] Write a Dockerfile myself (FROM, WORKDIR, COPY, RUN, CMD)
- [ ] Docker commands: build, run, ps, logs, stop
- [ ] kubectl commands: apply, get, describe, logs, delete