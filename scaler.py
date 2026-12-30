import math

RPS_PER_POD = 20   # starting estimate for one pod
MIN_PODS = 1
MAX_PODS = 5


def pods_needed(predicted_rps):
    """How many pods the predicted traffic needs, kept within safe limits."""
    pods = math.ceil(predicted_rps / RPS_PER_POD)
    pods = max(MIN_PODS, pods)   # never below the minimum
    pods = min(MAX_PODS, pods)   # never above the maximum
    return pods


if __name__ == "__main__":
    for rps in [0, 15, 21, 78, 500]:
        print(rps, "->", pods_needed(rps))