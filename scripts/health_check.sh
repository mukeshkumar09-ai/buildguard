#!/usr/bin/env bash
# Checks the server: disk, memory, DNS, containers, ports and the service.
# Usage: bash scripts/health_check.sh      (exit code 1 if anything failed)
set -uo pipefail
cd "$(dirname "$0")" || exit 1
source common.sh

failed=0

# report "what was checked" "details" command...   (OK if the command succeeds)
report() {
    local name=$1 details=$2
    shift 2
    if "$@" >/dev/null 2>&1; then
        printf 'OK    %-22s %s\n' "$name" "$details"
    else
        printf 'FAIL  %-22s %s\n' "$name" "$details"
        failed=1
    fi
}

port_open() {
    timeout 3 bash -c "</dev/tcp/$1/$2"
}

is_running() {
    [ "$(docker inspect --format '{{.State.Running}}' "$1")" = true ]
}

disk=$(df -P / | awk 'NR==2 {print int($5)}')
report "Disk" "${disk}% used (limit 85%)" [ "$disk" -lt 85 ]

memory=$(awk '/MemAvailable/ {print int($2 / 1024)}' /proc/meminfo)
report "Memory" "${memory} MB available (minimum 300 MB)" [ "$memory" -gt 300 ]

for host in github.com registry-1.docker.io; do
    report "DNS" "$host" getent hosts "$host"
done

for name in buildguard-jenkins buildguard-db buildguard-analyzer buildguard; do
    report "Container" "$name" is_running "$name"
done

if [ -f /.dockerenv ]; then
    ports="jenkins:8080 db:5432 buildguard:8080"
else
    ports="localhost:8082 localhost:8081"
fi
for address in $ports; do
    report "Port" "$address" port_open "${address%:*}" "${address#*:}"
done

report "Service" "$APP_URL/health" curl -fsS --max-time 3 "$APP_URL/health"

if [ "$failed" -eq 0 ]; then
    echo "Everything is healthy"
else
    echo "Some checks failed"
fi
exit "$failed"
