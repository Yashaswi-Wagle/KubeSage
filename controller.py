"""Apply the forecast's decisions to the cluster. Stop with Ctrl+C."""
import json
import subprocess
import time

from apply import scale

KUBECTL = ["kubectl", "--context", "kubesage", "-n", "default"]
STALE_AFTER = 20   # seconds without a new decision before we stop trusting it


def read_decision():
    try:
        with open("data/decision.json") as file:
            return json.load(file)
    except (OSError, ValueError):   # missing or half-written file
        return None


def main():
    last_stamp = (read_decision() or {}).get("time")   # ignore an old file
    last_new = None
    current = None
    subprocess.run(KUBECTL + ["delete", "hpa", "catalog", "--ignore-not-found"], check=True, timeout=20)
    try:
        while True:
            decision = read_decision()
            if decision and decision["time"] != last_stamp:
                last_stamp = decision["time"]
                last_new = time.monotonic()
                if decision["pods"] != current:
                    current = decision["pods"]
                    print(time.strftime("%H:%M:%S"), "scaling to", current, flush=True)
                    scale(current)
            elif last_new is None or time.monotonic() - last_new > STALE_AFTER:
                print(time.strftime("%H:%M:%S"), "no fresh decision -> leaving pods as they are", flush=True)
            time.sleep(5)
    except KeyboardInterrupt:
        print("stopping")
    finally:
        subprocess.run(KUBECTL + ["apply", "-f", "k8s/hpa.yaml"], timeout=30)   # hand back to HPA


if __name__ == "__main__":
    main()