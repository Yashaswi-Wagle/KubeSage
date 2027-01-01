# KubeSage

A learning project: can forecasting traffic 30 seconds ahead scale a Kubernetes service
better than the built-in Horizontal Pod Autoscaler (HPA)?

**Short answer so far: no clear advantage.** With the same 60 s scale-down wait, both
gave 21 ms p95 latency, using 2.55 (forecast) and 2.45 (HPA) pods on average.

## How it works

1. A FastAPI service runs in Minikube and exposes request metrics.
2. Prometheus collects the metrics.
3. `live.py` uses XGBoost to forecast requests per second 30 s ahead, converts that
   to a pod count (35 requests/s per pod, 1 to 5 pods) and writes `data/decision.json`.
4. `controller.py` applies the decision. The HPA is removed only while fresh, valid
   decisions arrive, and is restored when they stop.

## Results

Periodic load, 10 minutes, one run each, no failed requests:

| | Forecast scaler | HPA (300 s wait) | HPA (60 s wait) |
|---|---|---|---|
| p95 latency | 21 ms | 22 ms | 21 ms |
| Average pods | 2.55 | 3.53 | 2.45 |

The saving against the default HPA disappears when the HPA gets the same wait.

These runs used an earlier version of `live.py` and `controller.py` and have not been
repeated on the current code. An earlier run pair went badly for the forecast scaler
(p95 780 ms against 180 ms) while `live.py` had a bug: see experiment 19.

Forecast error (MAE, requests/s, lower is better):

| Method | Periodic | Random | Bursty |
|---|---|---|---|
| Persistence | 29.28 | 11.96 | 29.11 |
| Seasonal | 0.36 | n/a | 0.52 |
| XGBoost | 0.38 | 25.06 | 0.40 |

XGBoost is about equal to a simple seasonal rule on repeating traffic, and much worse
than persistence on random traffic. Full details and failed attempts: `EXPERIMENTS.md`.

## Setup (Windows, PowerShell)

Needs Docker Desktop, Minikube, kubectl and Python.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

minikube start -p kubesage --driver=docker
minikube -p kubesage addons enable metrics-server
docker build -t kubesage-catalog:0.3 .
minikube -p kubesage image load kubesage-catalog:0.3
docker build -t kubesage-ml ml

kubectl --context kubesage apply -f k8s/deployment.yaml -f k8s/service.yaml
kubectl --context kubesage apply -f k8s/kube-state-metrics.yaml -f k8s/prometheus.yaml
kubectl --context kubesage apply -f k8s/hpa.yaml
```

## Run

Keep this running in its own window:

```powershell
kubectl --context kubesage port-forward service/prometheus 9090:9090
```

Generate load (check the node address with `minikube -p kubesage ip`):

```powershell
docker run --rm --network kubesage -e PATTERN=periodic -e DURATION=300 -v "${PWD}\loadtests:/mnt/locust" locustio/locust -f /mnt/locust/shapes.py --host http://192.168.58.2:30080 --headless --only-summary
```

Training data is not in Git. Before the first forecast run, generate 30 minutes of
periodic load (`DURATION=1800`), run `python export_data.py`, and put the new file name
into `train_model()` in `live.py`.

Then, in two windows:

```powershell
docker run --rm -v "${PWD}:/work" kubesage-ml python live.py
python controller.py
```

## Tests

```powershell
python -m pytest -q
```

## Limitations

- If the controller is killed or the machine crashes, the HPA stays deleted.
  Restore it with `kubectl --context kubesage apply -f k8s/hpa.yaml`.
- The request rate counts completed requests, so an overloaded service can look like
  falling traffic.
- For the first 90 s of traffic there is no forecast; current traffic is used.
- One disturbed traffic cycle can spoil the next forecast (experiment 18).
- Restarting `live.py` forgets recent suggestions, so it can scale down at once.
- Synthetic traffic, one laptop, few runs. Not production-ready.
- Anomaly detection (`anomaly.py`) is offline only, with no labelled faults.