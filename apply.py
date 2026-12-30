import subprocess
import sys

MIN_PODS = 1
MAX_PODS = 5


def scale(pods):
    """Set the number of catalog pods. Refuses anything outside the limits."""
    if not MIN_PODS <= pods <= MAX_PODS:
        print(f"refused: {pods} is outside {MIN_PODS}-{MAX_PODS}")
        return
    subprocess.run(
        ["kubectl", "--context", "kubesage", "-n", "default",
         "scale", "deployment/catalog", f"--replicas={pods}"],
        check=True,
        timeout=20,
    )


if __name__ == "__main__":
    scale(int(sys.argv[1]))