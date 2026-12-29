"""Export the latest load-test run from Prometheus to a CSV file."""
import csv
import json
import math
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

PROMETHEUS = "http://127.0.0.1:9090"
STEP = 5             # seconds between rows
LOOK_BACK = 48 * 60 * 60  # search the last 2 days (all that Prometheus keeps)
CHUNK = 6 * 60 * 60       # Prometheus limits points per request, so ask in pieces

# column name -> PromQL query
QUERIES = {
    "rps": 'sum(rate(catalog_requests_total[30s]))',
    "p95_seconds": 'histogram_quantile(0.95, sum by (le) (rate(catalog_request_seconds_bucket[1m])))',
    "pods": 'sum(kube_deployment_status_replicas_available{deployment="catalog"})',
    "cpu_cores": 'sum(rate(container_cpu_usage_seconds_total{container="catalog"}[1m]))',
    "memory_bytes": 'sum(container_memory_working_set_bytes{container="catalog"})',
}


def query_range(query, start, end):
    """Ask Prometheus for one measurement over time. Returns {timestamp: value}."""
    points = {}
    for chunk_start in range(start, end, CHUNK):
        chunk_end = min(chunk_start + CHUNK, end)
        params = urllib.parse.urlencode(
            {"query": query, "start": chunk_start, "end": chunk_end, "step": STEP})
        url = f"{PROMETHEUS}/api/v1/query_range?{params}"
        with urllib.request.urlopen(url, timeout=30) as response:
            result = json.load(response)["data"]["result"]
        if not result:
            continue
        for timestamp, text in result[0]["values"]:
            value = float(text)
            if not math.isnan(value):
                points[int(float(timestamp))] = value
    return points


def longest_busy_block(rps):
    """Timestamps of the longest unbroken stretch with traffic (more than 1 request/s)."""
    best, current = [], []
    for timestamp in sorted(rps):
        busy = rps[timestamp] > 1
        if busy and (not current or timestamp - current[-1] == STEP):
            current.append(timestamp)
        else:
            current = [timestamp] if busy else []
        if len(current) > len(best):
            best = current
    return best


def main():
    end = int(time.time()) // STEP * STEP
    start = end - LOOK_BACK
    data = {name: query_range(query, start, end) for name, query in QUERIES.items()}

    times = longest_busy_block(data["rps"])
    if not times:
        raise SystemExit("No traffic found in the last 2 days. Is this the right Prometheus?")

    Path("data").mkdir(exist_ok=True)
    path = Path("data") / f"run_{datetime.fromtimestamp(times[0]):%Y%m%d_%H%M}.csv"
    with path.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["time", *QUERIES])
        for t in times:
            when = datetime.fromtimestamp(t).isoformat()
            writer.writerow([when, *[data[name].get(t, "") for name in QUERIES]])

    print(f"Saved {len(times)} rows to {path}")
    for name in QUERIES:
        missing = sum(1 for t in times if t not in data[name])
        print(f"  {name}: {missing} missing")


if __name__ == "__main__":
    main()
