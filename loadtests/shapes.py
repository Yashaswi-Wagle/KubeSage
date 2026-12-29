import math
import os
import random

from locust import LoadTestShape

from locustfile import ShopUser   # reuse your fake user
DURATION = int(os.getenv("DURATION", "360"))   # seconds
PATTERN = os.getenv("PATTERN", "periodic")

rng = random.Random(42)           # fixed seed: same "random" numbers each run
RANDOM_LEVELS = [rng.randint(5, 80) for _ in range(DURATION // 30)]


class TrafficShape(LoadTestShape):
    def tick(self):               # Locust calls this about once a second
        t = self.get_run_time()   # seconds since the start
        if t >= DURATION:
            return None           # stop the test

        if PATTERN == "constant":
            users = 30
        elif PATTERN == "ramp":
            users = 5 + int(75 * t / DURATION)
        elif PATTERN == "spike":
            users = 100 if t >= 60 else 10
        elif PATTERN == "periodic":
            users = round(45 + 35 * math.sin(2 * math.pi * t / 120))
        elif PATTERN == "random":
            users = RANDOM_LEVELS[int(t // 30)]
        elif PATTERN == "bursty":
            users = 100 if t % 90 < 15 else 10
        else:
            raise ValueError("Unknown PATTERN")

        return users, 50          # target users, users added or removed per second