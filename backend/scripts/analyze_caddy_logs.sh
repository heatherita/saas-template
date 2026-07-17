#!/usr/bin/env bash
set -euo pipefail

CONTAINER="saas-portal-caddy"
SINCE="$(date -d 'today 00:00' --iso-8601=seconds)"
TOP_N=15
VERBOSE=0

usage() {
  cat <<EOF
Usage: $0 [-c CONTAINER] [-s SINCE_ISO8601] [-n TOP_N] [-v]
  -c   Docker container name (default: saas-portal-caddy)
  -s   Since timestamp (ISO-8601) or relative (e.g. '2h', '30m'); default: today 00:00
  -n   Top N rows to display (default: 15)
  -v   Verbose mode (prints commands as they run)
  -h   Show this help message
EOF
}

log_cmd() {
  if [[ "$VERBOSE" -eq 1 ]]; then
    echo -e "\nRunning: $*\n"
  fi
  eval "$@"
}

while getopts ":c:s:n:vh" opt; do
  case $opt in
    c) CONTAINER="$OPTARG" ;;
    s) SINCE="$OPTARG" ;;
    n) TOP_N="$OPTARG" ;;
    v) VERBOSE=1 ;;
    h) usage; exit 0 ;;
    \?) usage; exit 1 ;;
  esac
done

TMP="$(mktemp)"
cleanup(){ rm -f "$TMP"; }
trap cleanup EXIT

echo "Fetching logs from '$CONTAINER' since '$SINCE'..."
CMD_FETCH="docker logs --since \"$SINCE\" \"$CONTAINER\" 2>&1"
CMD_PARSE="jq -r 'select(.request != null and .request.uri != null)
  | \"\(.ts)\t\(.request.remote_ip // \"-\")\t\(.request.method // \"-\")\t\(.request.uri)\t\(.status // 0)\"'"

CMD_FORMAT="awk -F'\t' '{
  split(\$1,s,/\\./); t=s[1];
  printf \"%s\t%s\t%s\t%s\t%s\\n\", strftime(\"%Y-%m-%d %H:%M:%S\", t), \$2, \$3, \$4, \$5
}' > \"$TMP\""

log_cmd "$CMD_FETCH | $CMD_PARSE | $CMD_FORMAT"

TOTAL=$(wc -l < "$TMP" | tr -d ' ')
echo
echo "================= ANSWERBANK TRAFFIC (since $SINCE) ================="
echo "Total requests: $TOTAL"
echo

log_cmd "awk -F'\t' '{h=substr(\$1,1,13) \":00\"; c[h]++} END{for(k in c) printf \"%s\t%d\\n\", k, c[k]}' \"$TMP\" | sort | column -t" \
  | sed 's/^/  /' | { echo "-- Requests by hour --"; cat; }

echo
log_cmd "awk -F'\t' '{print \$4}' \"$TMP\" | sort | uniq -c | sort -nr | head -n \"$TOP_N\"" \
  | sed 's/^/  /' | { echo "-- Top endpoints (URI) --"; cat; }

echo
log_cmd "awk -F'\t' '{print \$2}' \"$TMP\" | sort | uniq -c | sort -nr | head -n \"$TOP_N\"" \
  | sed 's/^/  /' | { echo "-- Unique visitors (by IP) --"; cat; }

echo
echo "-- IP details (top visitors) --"
TOP_IPS=$(awk -F'\t' '{print $2}' "$TMP" | sort | uniq -c | sort -nr | head -10 | awk '{print $2}')
/home/appuser/scripts/ip_insights.sh $TOP_IPS 2>/dev/null

echo
log_cmd "awk -F'\t' '\$5 ~ /^[45]/ {print \$5 \"\t\" \$4}' \"$TMP\" | sort | uniq -c | sort -nr | head -n \"$TOP_N\"" \
  | sed 's/^/  /' | { echo "-- Top errors (4xx/5xx by status and URI) --"; cat; }

echo
log_cmd "tail -n 20 \"$TMP\" | column -t" \
  | sed 's/^/  /' | { echo "-- Recent hits --"; cat; }
