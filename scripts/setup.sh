#!/bin/bash
set -e

echo "======================================="
echo "  ESPAP - Setup Script"
echo "  Enterprise Security Posture Assessment Platform"
echo "======================================="
echo ""

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "[1/5] Checking prerequisites..."
command -v docker >/dev/null 2>&1 || { echo "Error: Docker is required but not installed."; exit 1; }
command -v docker-compose >/dev/null 2>&1 || { echo "Error: Docker Compose is required but not installed."; exit 1; }
echo "  Docker: $(docker --version)"
echo "  Docker Compose: $(docker-compose --version)"

echo ""
echo "[2/5] Setting up environment configuration..."
if [ ! -f "$PROJECT_DIR/.env" ]; then
    cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
    echo "  Created .env from .env.example"
    echo "  IMPORTANT: Update SECRET_KEY in .env for production use!"
else
    echo "  .env file already exists"
fi

echo ""
echo "[3/5] Building Docker images..."
docker-compose -f "$PROJECT_DIR/docker-compose.yml" build
echo "  Docker images built successfully"

echo ""
echo "[4/5] Starting services..."
docker-compose -f "$PROJECT_DIR/docker-compose.yml" up -d
echo "  Services started"

echo ""
echo "[5/5] Waiting for services to be healthy..."
echo "  Waiting for PostgreSQL..."
sleep 5
echo "  Waiting for Redis..."
sleep 2
echo "  All services should be ready"

echo ""
echo "======================================="
echo "  ESPAP is now running!"
echo "======================================="
echo ""
echo "  Frontend:  http://localhost:3000"
echo "  Backend:   http://localhost:8000"
echo "  API Docs:  http://localhost:8000/docs"
echo ""
echo "  Default access:"
echo "    Register at /register to create an account"
echo ""
echo "  To stop all services:"
echo "    docker-compose down"
echo ""
echo "  To view logs:"
echo "    docker-compose logs -f"
echo ""
