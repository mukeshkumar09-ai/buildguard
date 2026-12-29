#!/usr/bin/env bash
# Prepares a new Ubuntu server and starts BuildGuard. Safe to run again.
# Usage: bash scripts/setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v docker >/dev/null; then
    echo "Installing Docker"
    sudo apt-get update
    sudo apt-get install -y docker.io docker-compose-v2 docker-buildx
fi
sudo usermod -aG docker "$(id -un)"   # use docker without sudo after the next login

if [ ! -f .env ]; then
    echo "Creating .env with a random database password"
    cp .env.example .env
    sed -i "s/^DB_PASSWORD=.*/DB_PASSWORD=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')/" .env
    chmod 600 .env   # only this user can read the secrets
fi

# Jenkins needs the group that owns the Docker socket.
if ! grep -q '^DOCKER_GID=' .env; then
    echo "DOCKER_GID=$(stat -c %g /var/run/docker.sock)" >> .env
fi

sudo docker compose up -d --build jenkins db

echo "Jenkins is starting on port 8082."
echo "Next: create a Jenkins API token, add it to .env, then run:"
echo "  sudo docker compose up -d --build analyzer"
