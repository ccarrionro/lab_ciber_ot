#!/usr/bin/env bash
set -e

LAB_REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TW_SRC="$LAB_REPO/purdue-live-twin"
REPL_GEN="$LAB_REPO/replicas_ot/traffic"

echo "=== [1/4] Actualizando purdue-live-twin (UI + Backend) ==="
docker start purdue-live-twin >/dev/null 2>&1 || true
docker cp "$TW_SRC/server.py"  purdue-live-twin:/app/server.py
docker cp "$TW_SRC/index.html" purdue-live-twin:/app/index.html
docker cp "$TW_SRC/img/."      purdue-live-twin:/app/img/
docker restart purdue-live-twin >/dev/null
sleep 2

echo "=== [2/4] Iniciando nodos de Fase 1 (Z0 + N1 + FW opcional) ==="
for c in n1-sw-industrial n1-plc-sim z0-sensores-sim z0-actuadores-sim; do
  curl -s "http://localhost:8090/api/docker/control?action=start&target=$c" >/dev/null
done
sleep 2

echo "=== [3/4] Asegurando listeners y generadores multiprotocolo ==="
for c in n1-plc-sim n1-plc-linea1 n3-nodered-scada; do
  if [ "$(docker inspect -f '{{.State.Running}}' "$c" 2>/dev/null)" = "true" ]; then
    docker cp "$REPL_GEN/ot_servers_stub.py" "$c:/tmp/ot_servers_stub.py" >/dev/null 2>&1 || true
    docker exec -d "$c" sh -c "pgrep -f ot_servers_stub.py >/dev/null || python3 /tmp/ot_servers_stub.py > /tmp/ot_stub.log 2>&1"
  fi
done

for pair in "z0-sensores-sim:sensores" "z0-actuadores-sim:actuadores" "n2-hmi-sim:hmi" "n3-nodered-scada:scada"; do
  c="${pair%%:*}"
  role="${pair##*:}"
  if [ "$(docker inspect -f '{{.State.Running}}' "$c" 2>/dev/null)" = "true" ]; then
    docker cp "$REPL_GEN/ot_traffic_gen.py" "$c:/tmp/ot_traffic_gen.py" >/dev/null 2>&1 || true
    docker exec -d "$c" sh -c "pgrep -f 'ot_traffic_gen.py $role' >/dev/null || python3 /tmp/ot_traffic_gen.py $role > /tmp/ot_gen.log 2>&1"
  fi
done

echo "=== [4/4] Verificando API de tráfico ==="
curl -s http://localhost:8090/api/z0/traffic | head -c 300 ; echo ""
echo ""
echo "[OK] Fase 1 lista en: http://localhost:8090/ (pulsa Ctrl + F5 si ya la tenías abierta)"
