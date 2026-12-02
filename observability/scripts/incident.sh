#!/usr/bin/env bash
# Trigger / clear demo incidents against the running stack.
#   ./scripts/incident.sh errors     40% 5xx errors + ~0.8s extra latency  (HighErrorRate, HighRequestLatencyP95)
#   ./scripts/incident.sh outage     stop the app container               (InstanceDown, inhibits the others)
#   ./scripts/incident.sh recover    clear injected faults and restart the app
#   ./scripts/incident.sh status     show current alert state in Prometheus and Alertmanager
set -euo pipefail
APP=${APP:-http://localhost:8000}
PROM=${PROM:-http://localhost:9090}
AM=${AM:-http://localhost:9093}

case "${1:-}" in
  errors)  curl -fsS -X POST "$APP/chaos?error_rate=0.4&latency=0.8"; echo ;;
  outage)  docker stop app ;;
  recover) docker start app >/dev/null 2>&1 || true
           sleep 3; curl -fsS -X POST "$APP/chaos?error_rate=0&latency=0"; echo ;;
  status)  echo "== Prometheus alerts";   curl -fsS "$PROM/api/v1/alerts" | python3 -c \
             "import sys,json; [print(' ',a['labels']['alertname'],a['state']) for a in json.load(sys.stdin)['data']['alerts']] or print('  none')"
           echo "== Alertmanager alerts"; curl -fsS "$AM/api/v2/alerts?inhibited=true" | python3 -c \
             "import sys,json; d=json.load(sys.stdin); [print(' ',a['labels']['alertname'],a['status']['state']) for a in d] or print('  none')" ;;
  *) sed -n '2,6p' "$0"; exit 1 ;;
esac
