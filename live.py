"""Forecast traffic and write the pod suggestion to data/decision.json."""
import json
import os
import time
import urllib.parse
import urllib.request
from collections import deque

import pandas as pd
from xgboost import XGBRegressor

from scaler import pods_needed

PROMETHEUS = "http://host.docker.internal:9090"   # your port-forward, seen from Docker
FEATURES = ["rps", "rps_prev", "rps_prev2", "rps_season"]
history = deque()   # (time, pods) suggestions from the last 60 seconds


def train_model():
    df = pd.read_csv("data/run_20261228_1727.csv").iloc[12:-12].copy()
    df["rps_prev"] = df["rps"].shift(1)
    df["rps_prev2"] = df["rps"].shift(2)
    df["rps_season"] = df["rps"].shift(18)
    df["rps_future"] = df["rps"].shift(-6)
    df = df.dropna()
    model = XGBRegressor(n_estimators=100, max_depth=3, learning_rate=0.1, random_state=42)
    model.fit(df[FEATURES], df["rps_future"])
    return model


def recent(query, end):
    """Values for the last 2 minutes, one every 5 seconds: {timestamp: value}."""
    params = urllib.parse.urlencode({"query": query, "start": end - 120, "end": end, "step": 5})
    with urllib.request.urlopen(f"{PROMETHEUS}/api/v1/query_range?{params}", timeout=10) as r:
        result = json.load(r)["data"]["result"]
    return {int(float(t)): float(v) for t, v in result[0]["values"]} if result else {}


def smoothed_pods(history, now, pods):
    """Remember this suggestion and return the biggest one from the last 60 seconds."""
    history.append((now, pods))
    while history[0][0] <= now - 60:
        history.popleft()
    return max(value for _, value in history)


def decide(model):
    end = int(time.time()) // 5 * 5
    rps = recent("sum(rate(catalog_requests_total[30s]))", end)
    pods = recent('sum(kube_deployment_status_replicas_available{deployment="catalog"})', end)

    if end not in rps or rps[end] < 1:
        return "no traffic or missing data -> no decision"

    times = [end, end - 5, end - 10, end - 90]
    if all(rps.get(t, 0) >= 1 for t in times):
        row = pd.DataFrame([[rps[t] for t in times]], columns=FEATURES)
        forecast = float(model.predict(row)[0])
    else:
        forecast = rps[end]   # not enough history yet: use current traffic

    current = int(pods[end]) if end in pods else "?"
    raw = pods_needed(forecast)
    # no recent history (start or long gap): do not scale down for the first 60 s
    if not history or history[-1][0] <= end - 60:
        if current == "?":
            return "pod count unknown -> no decision"
        history.append((end, min(max(current, 1), 5)))
    use = smoothed_pods(history, end, raw)
    with open("data/decision.tmp", "w") as file:
        json.dump({"time": time.time(), "pods": use}, file)
    os.replace("data/decision.tmp", "data/decision.json")   # never half-written
    return (f"rps now {rps[end]:5.1f} | in 30 s {forecast:5.1f} | "
            f"pods now {current} | raw {raw} | would use {use}")


if __name__ == "__main__":
    model = train_model()
    print("Forecaster started. Press Ctrl+C to stop.")
    while True:
        try:
            message = decide(model)
        except (OSError, ValueError) as error:
            message = f"error -> no decision ({error})"
        print(time.strftime("%H:%M:%S", time.gmtime(time.time() + 19800)), message, flush=True)
        time.sleep(5)