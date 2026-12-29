#!/usr/bin/env bash
# Starts a new version. If it is not healthy, brings back the last good one.
# Usage: bash scripts/deploy.sh buildguard-app:12
set -euo pipefail
cd "$(dirname "$0")"
source common.sh

IMAGE=${1:?Usage: deploy.sh IMAGE}

if start_service "$IMAGE" && is_healthy; then
    # Remember this version as "stable" and the one before it as "previous".
    if image_id buildguard-app:stable >/dev/null &&
        [ "$(image_id buildguard-app:stable)" != "$(image_id "$IMAGE")" ]; then
        docker tag buildguard-app:stable buildguard-app:previous
    fi
    docker tag "$IMAGE" buildguard-app:stable
    echo "Deployed $IMAGE"
else
    echo "Service did not become healthy"
    docker logs "$CONTAINER" 2>&1 || true
    bash rollback.sh || true
    exit 1
fi
