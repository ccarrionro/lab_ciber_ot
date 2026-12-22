#!/usr/bin/env bash
set -euo pipefail

LAB="/mnt/c/tmp/CS_OT/LAB"

echo "[1/4] Guardando estado de Redis (ntopng-ot) en disco..."
if docker ps --format '{{.Names}}' | grep -qx "redis-ntopng"; then
  docker exec redis-ntopng redis-cli -p 6380 SAVE >/dev/null && echo "      OK: Redis volcado a disco (ntopng_redis_ext)"
else
  echo "      Aviso: redis-ntopng no estaba en ejecución."
fi

echo "[2/4] Deteniendo ntopng-ot y redis-ntopng..."
docker stop ntopng-ot redis-ntopng purdue-live-twin 2>/dev/null || true

echo "[3/4] Deteniendo Zona 0 / OT Studio (:8085)..."
docker compose -f "$LAB/zona0-analisis/docker-compose.yml" stop 2>/dev/null || true

echo "[4/4] Deteniendo Fases 1, 2 y 3 de Purdue..."
docker compose -f "$LAB/fase3-scada-hmi-oss/docker-compose.yml" stop 2>/dev/null || true
docker compose -f "$LAB/fase3-supervision-historizacion/docker-compose.yml" stop 2>/dev/null || true
docker compose -f "$LAB/fase2-control-campo/docker-compose.yml" stop 2>/dev/null || true
docker compose -f "$LAB/fase1-infra-purdue/docker-compose.yml" stop 2>/dev/null || true

echo ""
echo "Laboratorio detenido de forma segura (volúmenes y configuraciones intactos)."
echo "Contenedores que siguen activos (si hay alguno):"
docker ps --format "table {{.Names}}\t{{.Status}}"
