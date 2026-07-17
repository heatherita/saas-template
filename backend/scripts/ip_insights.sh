#!/usr/bin/env bash
set -euo pipefail

CACHE="${HOME}/.ip_insights_cache.tsv"
API="http://ip-api.com/json"   # no key, but rate-limited

mkdir -p "$(dirname "$CACHE")"
touch "$CACHE"

lookup_ip() {
  local ip="$1"
  # check cache
  if grep -q "^${ip}\t" "$CACHE"; then
    grep "^${ip}\t" "$CACHE"
    return
  fi

  # query API
  data=$(curl -s "${API}/${ip}?fields=status,country,regionName,city,org,query")
  status=$(echo "$data" | jq -r '.status')
  if [ "$status" != "success" ]; then
    echo -e "${ip}\tUNKNOWN\tUNKNOWN\tUNKNOWN\tUNKNOWN" | tee -a "$CACHE"
    return
  fi

  country=$(echo "$data" | jq -r '.country')
  region=$(echo "$data"   | jq -r '.regionName')
  city=$(echo "$data"     | jq -r '.city')
  org=$(echo "$data"      | jq -r '.org')

  echo -e "${ip}\t${country}\t${region}\t${city}\t${org}" | tee -a "$CACHE"
}

if [ $# -eq 0 ]; then
  echo "Usage: $0 ip1 [ip2 ...]" >&2
  exit 1
fi

for ip in "$@"; do
  lookup_ip "$ip"
done
