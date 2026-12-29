# shellcheck shell=bash disable=SC2034
# Shared by the other scripts. Use it with: source common.sh
CONTAINER=buildguard

# Inside Docker (Jenkins) containers are reached by name, elsewhere by port.
if [ -f /.dockerenv ]; then
    APP_URL=http://buildguard:8080
else
    APP_URL=http://localhost:8081
fi

image_id() {
    docker image inspect --format '{{.Id}}' "$1" 2>/dev/null
}

start_service() {
    echo "Starting $1"
    docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
    docker run -d --name "$CONTAINER" --restart unless-stopped \
        --network buildguard -p 127.0.0.1:8081:8080 "$1" >/dev/null
}

# Asks the service up to 5 times whether it is alive.
is_healthy() {
    for _ in 1 2 3 4 5; do
        if curl -fsS --max-time 3 "$APP_URL/health"; then
            echo
            return 0
        fi
        sleep 2
    done
    return 1
}
