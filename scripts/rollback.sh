#!/usr/bin/env bash
# Goes back to a version that worked:
#   if the running version is bad, back to "stable";
#   if "stable" itself is running, back to "previous".
# Usage: bash scripts/rollback.sh
set -euo pipefail
cd "$(dirname "$0")"
source common.sh

running=$(docker inspect --format '{{.Image}}' "$CONTAINER" 2>/dev/null || true)
target=buildguard-app:stable
if [ -n "$running" ] && [ "$running" = "$(image_id "$target" || true)" ]; then
    target=buildguard-app:previous
fi

target_id=$(image_id "$target" || true)
if [ -z "$target_id" ] || [ "$target_id" = "$running" ]; then
    echo "No earlier version to go back to"
    exit 1
fi

start_service "$target"
if is_healthy; then
    docker tag "$target" buildguard-app:stable   # this is the good version now
    echo "Rolled back to $target"
else
    echo "The rolled back version is not healthy either"
    exit 1
fi
