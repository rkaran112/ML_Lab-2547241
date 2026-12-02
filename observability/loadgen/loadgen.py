"""Generates steady, mixed traffic against the demo app."""
import os
import random
import threading
import time
import urllib.error
import urllib.request

BASE = os.getenv("TARGET", "http://app:8000")
WORKERS = int(os.getenv("WORKERS", "4"))
PAUSE = float(os.getenv("PAUSE", "0.15"))
PATHS = [("/api/predict", 60), ("/api/report", 15), ("/", 15), ("/api/missing-resource", 10)]


def worker():
    paths, weights = zip(*PATHS)
    while True:
        path = random.choices(paths, weights)[0]
        try:
            urllib.request.urlopen(BASE + path, timeout=10).read()
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(random.uniform(0.5, 1.5) * PAUSE)


for _ in range(WORKERS):
    threading.Thread(target=worker, daemon=True).start()
print(f"load generator running against {BASE} with {WORKERS} workers", flush=True)
while True:
    time.sleep(3600)
