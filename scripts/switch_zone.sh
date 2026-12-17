#!/usr/bin/env bash
set -euo pipefail

cd /mnt/c/tmp/CS_OT/LAB
MODO="${1:-}"

apagar_todo() {
  docker compose -f zona0-analisis/docker-compose.yml down --remove-orphans 2>/dev/null || true
  docker compose -f fase1-infra-purdue/docker-compose.yml -f docker-compose.fase1-pro.yml down --remove-orphans 2>/dev/null || true
  docker ps -a --format '{{.Names}}' | grep -E '^(gw-|n[1-4]-|z0-|ot-)' | xargs -r docker rm -f 2>/dev/null || true
  docker network prune -f >/dev/null 2>&1 || true
}

case "$MODO" in
  zona0)
    apagar_todo
    docker compose -f zona0-analisis/docker-compose.yml up -d
    ;;
  fase1)
    apagar_todo
    docker compose -f fase1-infra-purdue/docker-compose.yml up -d
    ;;
  fase1-pro)
    apagar_todo
    docker compose -f fase1-infra-purdue/docker-compose.yml -f docker-compose.fase1-pro.yml up -d
    bash firewall/apply_fase1_pro_rules.sh
    ;;
  off)
    apagar_todo
    echo "[LAB-OT] Laboratorio detenido."
    ;;
  *)
    echo "Uso: bash scripts/switch_zone.sh [zona0 | fase1 | fase1-pro | off]"
    exit 1
    ;;
esac

docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
