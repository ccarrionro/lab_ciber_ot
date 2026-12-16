#!/usr/bin/env bash
set -e

echo "[1/4] Verificando arranque ordenado de contenedores Purdue..."
if [ "$(docker inspect -f '{{.State.Running}}' gw-purdue-fw 2>/dev/null)" != "true" ]; then
  docker start gw-purdue-fw >/dev/null
  sleep 2
fi

EXITED=$(docker ps -aq --filter "status=exited")
if [ -n "$EXITED" ]; then
  docker start $EXITED >/dev/null
  sleep 2
fi

echo "[2/4] Aplicando reglas inter-zona en tablas raw y filter del host..."
docker run --rm --net=host --privileged purdue-net-tools:local sh -c "
  iptables -t raw -C PREROUTING -s 10.10.0.0/16 -d 10.10.0.0/16 -j ACCEPT 2>/dev/null || \
    iptables -t raw -I PREROUTING 1 -s 10.10.0.0/16 -d 10.10.0.0/16 -j ACCEPT
  iptables -C DOCKER-USER -s 10.10.0.0/16 -d 10.10.0.0/16 -j ACCEPT 2>/dev/null || \
    iptables -I DOCKER-USER 1 -s 10.10.0.0/16 -d 10.10.0.0/16 -j ACCEPT
"

echo "[3/4] Asegurando reglas de monitorización en gw-purdue-fw..."
docker exec gw-purdue-fw sh -c "
  iptables-nft -C INPUT -s 10.10.30.30 -d 10.10.0.0/16 -p icmp -j ACCEPT 2>/dev/null || \
    iptables-nft -I INPUT 1 -s 10.10.30.30 -d 10.10.0.0/16 -p icmp -j ACCEPT
  iptables-nft -C FORWARD -s 10.10.30.30 -d 10.10.0.0/16 -j ACCEPT 2>/dev/null || \
    iptables-nft -I FORWARD 1 -s 10.10.30.30 -d 10.10.0.0/16 -j ACCEPT
  iptables-nft -C FORWARD -d 10.10.30.30 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT 2>/dev/null || \
    iptables-nft -I FORWARD 2 -d 10.10.30.30 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
"

echo "[4/4] Inyectando rutas estáticas 10.10.0.0/16 en nodos Z0, N1, N2, N3 y N4..."
for c in $(docker ps --format '{{.Names}}' | grep -v '^gw-purdue-fw$'); do
  IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$c")
  if [[ "$IP" == 10.10.* ]]; then
    GW=$(echo "$IP" | awk -F. '{print $1"."$2"."$3".254"}')
    docker run --rm --net="container:$c" --cap-add=NET_ADMIN --entrypoint ip purdue-net-tools:local \
      route replace 10.10.0.0/16 via "$GW" 2>/dev/null || true
  fi
done

echo "--- Comprobación de salud inter-zona desde Uptime Kuma ---"
for ip in 10.10.30.254 10.10.10.254 10.10.10.5 10.10.10.10 10.10.10.11 10.10.20.12 10.10.40.10; do
  printf "  %-14s -> " "$ip"
  docker exec n3-uptime-kuma ping -c 1 -W 1 "$ip" >/dev/null 2>&1 && echo "OK" || echo "FALLO"
done
