#!/usr/bin/env bash
set -e

echo "=== VERIFICACIÓN RÁPIDA GEMELO DIGITAL OT ==="
echo "[1/4] Restaurando red y rutas Purdue..."
~/restaurar_red_purdue.sh

if [ -f /home/carlos/lab/backup_gemelo_estable/gw_purdue_fw.rules ]; then
  echo "[2/4] Reaplicando reglas guardadas en gw-purdue-fw..."
  docker exec -i gw-purdue-fw iptables-nft-restore < /home/carlos/lab/backup_gemelo_estable/gw_purdue_fw.rules
fi

echo "[3/4] Estado de contenedores (esperado: 18+ activos):"
ACTIVOS=$(docker ps -q | wc -l)
echo "  -> Contenedores en ejecución: $ACTIVOS"
docker exec gw-purdue-fw ip -4 -br addr

echo "[4/4] Accesos web locales:"
for url in "http://localhost:8090" "http://localhost:3001" "http://localhost:1880" "http://localhost:1881" "http://localhost:8082" "http://localhost:8081"; do
  CODE=$(curl -s -o /dev/null -w "%{http_code}" -m 2 "$url" || echo "ERR")
  echo "  -> $url [HTTP $CODE]"
done
