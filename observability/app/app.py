"""Sample ML-inference style web service instrumented for Prometheus.

Exposes business endpoints plus /metrics. A /chaos endpoint lets us inject
latency and errors on demand so alerts can be demonstrated end to end.
"""
import os
import random
import threading
import time

from flask import Flask, jsonify, request, g
from prometheus_client import (
    CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest,
)

app = Flask(__name__)

REQUESTS = Counter(
    "app_http_requests_total", "Total HTTP requests",
    ["method", "endpoint", "status"],
)
LATENCY = Histogram(
    "app_http_request_duration_seconds", "HTTP request latency in seconds",
    ["endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
IN_PROGRESS = Gauge("app_http_requests_in_progress", "Requests currently being served")
PREDICTIONS = Counter("app_predictions_total", "Predictions served", ["label"])
APP_INFO = Gauge("app_info", "Static application info", ["version"])
APP_INFO.labels(version=os.getenv("APP_VERSION", "1.0.0")).set(1)

# Chaos state (shared across threads)
_chaos = {"error_rate": 0.0, "extra_latency": 0.0}
_lock = threading.Lock()


@app.before_request
def _start():
    g.start = time.perf_counter()
    if request.path not in ("/metrics",):
        IN_PROGRESS.inc()


@app.after_request
def _record(resp):
    if request.path != "/metrics":
        endpoint = request.url_rule.rule if request.url_rule else "unmatched"
        LATENCY.labels(endpoint).observe(time.perf_counter() - g.start)
        REQUESTS.labels(request.method, endpoint, str(resp.status_code)).inc()
        IN_PROGRESS.dec()
    return resp


def _apply_chaos():
    with _lock:
        err, lat = _chaos["error_rate"], _chaos["extra_latency"]
    if lat:
        time.sleep(lat * random.uniform(0.8, 1.2))
    if err and random.random() < err:
        return True
    return False


@app.route("/")
def index():
    time.sleep(random.uniform(0.002, 0.02))
    return jsonify(service="ml-inference-demo", status="ok")


@app.route("/api/predict", methods=["GET", "POST"])
def predict():
    if _apply_chaos():
        return jsonify(error="model backend failure"), 500
    time.sleep(random.uniform(0.01, 0.08))  # simulated inference time
    label = random.choices(["benign", "malignant"], weights=[63, 37])[0]
    PREDICTIONS.labels(label).inc()
    return jsonify(prediction=label)


@app.route("/api/report")
def report():
    if _apply_chaos():
        return jsonify(error="report generation failed"), 500
    time.sleep(random.uniform(0.05, 0.25))
    return jsonify(rows=random.randint(10, 500))


@app.route("/api/missing-resource")
def missing():
    return jsonify(error="not found"), 404


@app.route("/chaos", methods=["GET", "POST"])
def chaos():
    """POST /chaos?error_rate=0.4&latency=1.0  (use 0/0 to reset)."""
    if request.method == "POST":
        with _lock:
            _chaos["error_rate"] = float(request.args.get("error_rate", 0))
            _chaos["extra_latency"] = float(request.args.get("latency", 0))
    with _lock:
        return jsonify(_chaos)


@app.route("/healthz")
def healthz():
    return "ok"


@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, threaded=True)
