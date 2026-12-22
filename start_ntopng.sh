#!/usr/bin/env bash
set -euo pipefail

echo "[1/4] Asegurando volúmenes persistentes..."
docker volume create ntopng_data >/dev/null
docker volume create ntopng_redis_ext >/dev/null

echo "[2/4] Levantando redis-ntopng (puerto 6380, persistente)..."
docker rm -f redis-ntopng >/dev/null 2>&1 || true
docker run -d --name redis-ntopng --restart unless-stopped \
  --net=host \
  -v ntopng_redis_ext:/data \
  redis:alpine \
  redis-server --port 6380 --appendonly yes --save 60 1 >/dev/null

# Esperar a que Redis responda antes de arrancar ntopng
for i in $(seq 1 10); do
  if docker exec redis-ntopng redis-cli -p 6380 PING 2>/dev/null | grep -q "PONG"; then
    echo "      OK: redis-ntopng respondiendo en 127.0.0.1:6380"
    break
  fi
  sleep 1
done

echo "[3/4] Detectando interfaces bridge activas..."
BR_ARGS=""
for net in purdue_l1 purdue_dmz zona0-analisis_zona0_campo; do
  id=$(docker network inspect "$net" -f '{{.Id}}' 2>/dev/null | cut -c1-12 || true)
  if [ -n "$id" ] && ip link show "br-$id" >/dev/null 2>&1; then
    echo "      + $net -> br-$id"
    BR_ARGS="$BR_ARGS -i br-$id"
  fi
done

if [ -z "$BR_ARGS" ]; then
  echo "ERROR: No se encontró ninguna red activa (purdue_l1, purdue_dmz, zona0-analisis_zona0_campo)."
  exit 1
fi

echo "[4/4] Levantando ntopng-ot (puerto 3002 -> Redis 127.0.0.1:6380)..."
docker rm -f ntopng-ot >/dev/null 2>&1 || true
docker run -d --name ntopng-ot --restart unless-stopped \
  --net=host \
  -v ntopng_data:/var/lib/ntopng \
  ntop/ntopng:latest \
  --community $BR_ARGS -w 3002 -r 127.0.0.1:6380 --data-dir /var/lib/ntopng >/dev/null

sleep 4
CODE=$(curl -s -o /dev/null -w "%{http_code}" --max-time 3 http://localhost:3002/ || echo "000")
echo "Listo: ntopng-ot accesible en http://localhost:3002/ (HTTP $CODE)"
