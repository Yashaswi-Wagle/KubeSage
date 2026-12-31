"""Apply the forecast's decisions. The HPA takes over whenever forecasts stop. Ctrl+C to stop."""
import json
import subprocess
import time

from apply import scale

KUBECTL = ["kubectl", "--context", "kubesage", "-n", "default"]
STALE_AFTER = 20   # seconds without a new decision before handing back to the HPA


def read_decision():
    """Return a valid decision, or None if the file is missing, half-written or wrong."""
    try:
        with open("data/decision.json") as file:
            decision = json.load(file)
    except (OSError, ValueError):
        return None
    if not isinstance(decision, dict) or "time" not in decision or not isinstance(decision.get("pods"), int):
        return None
    return decision


def hpa_on():
    subprocess.run(KUBECTL + ["apply", "-f", "k8s/hpa.yaml"], check=True, timeout=30)


def hpa_off():
    subprocess.run(KUBECTL + ["delete", "hpa", "catalog", "--ignore-not-found"], check=True, timeout=20)


def log(message):
    print(time.strftime("%H:%M:%S"), message, flush=True)


def main():
    last_stamp = (read_decision() or {}).get("time")   # ignore an old file
    last_new = None
    current = None
    hpa_active = True
    hpa_on()
    log("HPA is in charge, waiting for forecasts")
    try:
        while True:
            decision = read_decision()
            if decision and decision["time"] != last_stamp:
                last_stamp = decision["time"]
                last_new = time.monotonic()
                if hpa_active:
                    log("fresh forecast -> forecast takes over")
                    hpa_off()
                    hpa_active = False
                    current = None
                if decision["pods"] != current:
                    current = decision["pods"]
                    log(f"scaling to {current}")
                    scale(current)
            elif not hpa_active and time.monotonic() - last_new > STALE_AFTER:
                log("forecasts stopped -> handing back to the HPA")
                hpa_on()
                hpa_active = True
            time.sleep(5)
    except KeyboardInterrupt:
        log("stopping")
    finally:
        hpa_on()


if __name__ == "__main__":
    main()