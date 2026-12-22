#!/usr/bin/env bash
set -euo pipefail

LAB="/mnt/c/tmp/CS_OT/LAB"

echo "[1/4] Levantando Fases 1, 2 y 3 de Purdue..."
docker compose -f "$LAB/fase1-infra-purdue/docker-compose.yml" up -d
docker compose -f "$LAB/fase2-control-campo/docker-compose.yml" up -d
docker compose -f "$LAB/fase3-supervision-historizacion/docker-compose.yml" up -d
docker compose -f "$LAB/fase3-scada-hmi-oss/docker-compose.yml" up -d

echo "[2/4] Levantando Zona 0 / OT Studio (:8085)..."
docker compose -f "$LAB/zona0-analisis/docker-compose.yml" up -d

echo "[3/4] Levantando redis-ntopng (:6380) y ntopng-ot (:3002)..."
bash "$LAB/start_ntopng.sh"

echo "[4/4] Verificando servicios web..."
sleep 3
for item in "3000:Wireshark" "3001:Uptime-Kuma" "3002:ntopng-ot" "5636:EveBox" "1880:Node-RED" "1881:FUXA-Z0" "1882:FUXA-Purdue" "8085:OT-Studio" "8090:Purdue-Live-Twin"; do
  port="${item%%:*}"
  name="${item##*:}"
  code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 2 "http://localhost:$port/" 2>/dev/null || echo "000")
  printf "  %-18s (:%s) -> HTTP %s\n" "$name" "$port" "$code"
done
