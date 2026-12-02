"""Generates grafana/dashboards/app-observability.json (run: python3 scripts/gen_dashboard.py)."""
import json
from pathlib import Path

DS = {"type": "prometheus", "uid": "prometheus"}
_id = 0


def nid():
    global _id
    _id += 1
    return _id


def target(expr, legend="", ref="A", instant=False):
    t = {"datasource": DS, "expr": expr, "legendFormat": legend, "refId": ref}
    if instant:
        t["instant"] = True
    return t


def stat(title, expr, x, w, unit="short", thresholds=None, decimals=None, desc=""):
    steps = thresholds or [{"color": "green", "value": None}]
    d = {"unit": unit, "thresholds": {"mode": "absolute", "steps": steps},
         "color": {"mode": "thresholds"}}
    if decimals is not None:
        d["decimals"] = decimals
    return {"id": nid(), "type": "stat", "title": title, "description": desc,
            "datasource": DS, "gridPos": {"x": x, "y": 0, "w": w, "h": 4},
            "targets": [target(expr)],
            "fieldConfig": {"defaults": d, "overrides": []},
            "options": {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                        "colorMode": "background", "graphMode": "area", "textMode": "auto",
                        "justifyMode": "center"}}


def ts(title, targets, x, y, w, h, unit="short", stack=False, thresholds=None, desc="", mn=None, mx=None):
    custom = {"drawStyle": "line", "lineWidth": 2, "fillOpacity": 18 if not stack else 55,
              "showPoints": "never", "spanNulls": True,
              "stacking": {"mode": "normal" if stack else "none", "group": "A"}}
    d = {"unit": unit, "custom": custom, "color": {"mode": "palette-classic"}}
    if mn is not None:
        d["min"] = mn
    if mx is not None:
        d["max"] = mx
    if thresholds:
        d["thresholds"] = {"mode": "absolute", "steps": thresholds}
        custom["thresholdsStyle"] = {"mode": "line"}
    return {"id": nid(), "type": "timeseries", "title": title, "description": desc,
            "datasource": DS, "gridPos": {"x": x, "y": y, "w": w, "h": h},
            "targets": targets, "fieldConfig": {"defaults": d, "overrides": []},
            "options": {"legend": {"displayMode": "table", "placement": "bottom",
                                   "calcs": ["mean", "max", "lastNotNull"]},
                        "tooltip": {"mode": "multi", "sort": "desc"}}}


G, Y, R = ({"color": c, "value": None} for c in ("green", "yellow", "red"))
red_above = lambda v: [{"color": "green", "value": None}, {"color": "red", "value": v}]

REQ = 'app_http_requests_total{job="ml-inference-app"}'
BUCKET = 'app_http_request_duration_seconds_bucket{job="ml-inference-app"}'

panels = [
    stat("Request rate", 'sum(rate(%s[1m]))' % REQ, 0, 4, "reqps", decimals=1),
    stat("Error rate (5xx)",
         '(sum(rate(app_http_requests_total{job="ml-inference-app",status=~"5.."}[1m])) or vector(0)) / sum(rate(%s[1m]))' % REQ,
         4, 4, "percentunit", [{"color": "green", "value": None}, {"color": "orange", "value": 0.02},
                                 {"color": "red", "value": 0.05}], decimals=1),
    stat("p95 latency", 'histogram_quantile(0.95, sum by (le) (rate(%s[1m])))' % BUCKET,
         8, 4, "s", [{"color": "green", "value": None}, {"color": "orange", "value": 0.3},
                     {"color": "red", "value": 0.5}], decimals=0),
    stat("In-flight requests", 'sum(app_http_requests_in_progress)', 12, 4, "short"),
    stat("Targets up", 'sum(up)', 16, 4, "short",
         [{"color": "red", "value": None}, {"color": "green", "value": 4}]),
    stat("Firing alerts", 'count(ALERTS{alertstate="firing"}) or vector(0)', 20, 4, "short",
         [{"color": "green", "value": None}, {"color": "red", "value": 1}]),

    ts("Request rate by endpoint",
       [target('sum by (endpoint) (rate(%s[1m]))' % REQ, "{{endpoint}}")], 0, 4, 12, 9, "reqps"),
    ts("Error ratio (5xx) vs 5% alert threshold",
       [target('(sum(rate(app_http_requests_total{job="ml-inference-app",status=~"5.."}[1m])) or vector(0)) / sum(rate(%s[1m]))' % REQ,
               "5xx ratio")],
       12, 4, 12, 9, "percentunit", thresholds=red_above(0.05), mn=0, mx=1),

    ts("Latency percentiles",
       [target('histogram_quantile(0.50, sum by (le) (rate(%s[1m])))' % BUCKET, "p50", "A"),
        target('histogram_quantile(0.95, sum by (le) (rate(%s[1m])))' % BUCKET, "p95", "B"),
        target('histogram_quantile(0.99, sum by (le) (rate(%s[1m])))' % BUCKET, "p99", "C")],
       0, 13, 12, 9, "s", thresholds=red_above(0.5), mn=0),
    ts("Responses by status code",
       [target('sum by (status) (rate(%s[1m]))' % REQ, "HTTP {{status}}")], 12, 13, 12, 9, "reqps", stack=True),

    ts("Predictions served by label",
       [target('sum by (label) (rate(app_predictions_total[1m]))', "{{label}}")], 0, 22, 8, 8, "ops"),
    ts("Host CPU usage",
       [target('100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[1m])) * 100)', "CPU %")],
       8, 22, 8, 8, "percent", mn=0, mx=100, thresholds=red_above(80)),
    ts("Host memory usage",
       [target('(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100', "Memory %")],
       16, 22, 8, 8, "percent", mn=0, mx=100, thresholds=red_above(90)),

    {"id": nid(), "type": "table", "title": "Active alerts (from Prometheus ALERTS series)",
     "datasource": DS, "gridPos": {"x": 0, "y": 30, "w": 24, "h": 7},
     "targets": [{**target('ALERTS{alertstate=~"firing|pending"}', "", instant=True), "format": "table"}],
     "transformations": [
         {"id": "organize", "options": {
             "excludeByName": {"Time": True, "Value": True, "__name__": True, "environment": True,
                               "cluster": True, "instance": True},
             "indexByName": {"alertname": 0, "alertstate": 1, "severity": 2, "job": 3}}}],
     "fieldConfig": {"defaults": {"custom": {"align": "auto"}}, "overrides": [
         {"matcher": {"id": "byName", "options": "alertstate"},
          "properties": [{"id": "custom.cellOptions", "value": {"type": "color-text"}},
                         {"id": "mappings", "value": [{"type": "value", "options": {
                             "firing": {"color": "red", "text": "firing"},
                             "pending": {"color": "orange", "text": "pending"}}}]}]}]},
     "options": {"showHeader": True}},
]

dash = {
    "uid": "app-observability", "title": "Application Observability",
    "tags": ["prometheus", "observability", "lab"], "timezone": "browser",
    "schemaVersion": 39, "version": 1, "editable": True, "refresh": "5s",
    "time": {"from": "now-15m", "to": "now"},
    "graphTooltip": 1, "panels": panels, "templating": {"list": []},
    "annotations": {"list": [{
        "name": "Alerts", "enable": True, "iconColor": "red",
        "datasource": DS, "expr": 'ALERTS{alertstate="firing"}',
        "titleFormat": "{{alertname}}", "textFormat": "{{severity}}"}]},
}
out = Path(__file__).resolve().parent.parent / "grafana" / "dashboards" / "app-observability.json"
out.write_text(json.dumps(dash, indent=2))
print("wrote", out)
