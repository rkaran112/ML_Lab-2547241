"""Tiny Alertmanager webhook receiver.

Alertmanager POSTs notifications to /alert. They are kept in memory and shown
on a simple HTML page at / so notification delivery can be verified visually.
"""
import html
import json
from datetime import datetime, timezone

from flask import Flask, request

app = Flask(__name__)
RECEIVED = []


@app.route("/alert", methods=["POST"])
@app.route("/alert/<receiver>", methods=["POST"])
def alert(receiver="default"):
    payload = request.get_json(force=True, silent=True) or {}
    RECEIVED.insert(0, {
        "time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "receiver": payload.get("receiver", receiver),
        "status": payload.get("status", "?"),
        "alerts": payload.get("alerts", []),
    })
    del RECEIVED[50:]
    print(json.dumps(payload)[:500], flush=True)
    return "", 200


@app.route("/")
def index():
    rows = []
    for n in RECEIVED:
        for a in n["alerts"]:
            lb, an = a.get("labels", {}), a.get("annotations", {})
            colour = "#d93025" if n["status"] == "firing" else "#188038"
            rows.append(
                f"<tr><td>{n['time']}</td>"
                f"<td style='color:{colour};font-weight:600'>{n['status'].upper()}</td>"
                f"<td>{html.escape(lb.get('alertname', ''))}</td>"
                f"<td>{html.escape(lb.get('severity', ''))}</td>"
                f"<td>{html.escape(n['receiver'])}</td>"
                f"<td>{html.escape(an.get('summary', ''))}</td></tr>"
            )
    body = "".join(rows) or "<tr><td colspan=6>No notifications received yet</td></tr>"
    return f"""<!doctype html><html><head><meta charset=utf-8>
<title>Alert Webhook Receiver</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;margin:24px;background:#fafafa}}
h1{{font-size:20px}}table{{border-collapse:collapse;width:100%;background:#fff}}
th,td{{border:1px solid #ddd;padding:8px 10px;font-size:14px;text-align:left}}
th{{background:#202124;color:#fff}}</style></head><body>
<h1>Alertmanager webhook receiver &mdash; notifications received: {len(RECEIVED)}</h1>
<table><tr><th>Received</th><th>Status</th><th>Alert</th><th>Severity</th>
<th>Receiver</th><th>Summary</th></tr>{body}</table></body></html>"""


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
