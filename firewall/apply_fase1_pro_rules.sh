#!/usr/bin/env bash
set -euo pipefail

FW_CONTAINER="gw-purdue-fw"
HMI_IP="10.10.2.10"
PLC_MODBUS_IP="10.10.1.10"
PLC_MULTI_IP="10.10.1.20"
SIS_IP="10.10.0.10"
BASTION_IP="10.10.35.10"

echo "[FW-PRO] Aplicando reglas DPI L7, SIS y SRA en $FW_CONTAINER..."

docker exec "$FW_CONTAINER" sh -c "
  # Habilitar IP forwarding
  sysctl -w net.ipv4.ip_forward=1 >/dev/null

  # Limpiar reglas previas de fase1-pro si existen (idempotencia)
  iptables -N OT_PURDUE_L7 2>/dev/null || iptables -F OT_PURDUE_L7
  iptables -D FORWARD -j OT_PURDUE_L7 2>/dev/null || true
  iptables -I FORWARD 1 -j OT_PURDUE_L7

  # C-00: Trafico stateful establecido
  iptables -A OT_PURDUE_L7 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

  # C-01: IT (10.10.4.0/24) -> Bastion SRA en IDMZ (10.10.35.10) solo SSH/HTTPS
  iptables -A OT_PURDUE_L7 -s 10.10.4.0/24 -d $BASTION_IP -p tcp -m multiport --dports 22,443 -j ACCEPT

  # C-02: Bloqueo estricto IT -> L2 / L1 / SIS
  iptables -A OT_PURDUE_L7 -s 10.10.4.0/24 -d 10.10.2.0/24 -j LOG --log-prefix 'PURDUE-DROP-IT-L2: '
  iptables -A OT_PURDUE_L7 -s 10.10.4.0/24 -d 10.10.2.0/24 -j DROP
  iptables -A OT_PURDUE_L7 -s 10.10.4.0/24 -d 10.10.1.0/24 -j LOG --log-prefix 'PURDUE-DROP-IT-L1: '
  iptables -A OT_PURDUE_L7 -s 10.10.4.0/24 -d 10.10.1.0/24 -j DROP
  iptables -A OT_PURDUE_L7 -s 10.10.4.0/24 -d 10.10.0.0/24 -j LOG --log-prefix 'PURDUE-DROP-IT-SIS: '
  iptables -A OT_PURDUE_L7 -s 10.10.4.0/24 -d 10.10.0.0/24 -j DROP

  # C-03: Bastion SRA (IDMZ) -> L2 (Administracion controlada)
  iptables -A OT_PURDUE_L7 -s $BASTION_IP -d 10.10.2.0/24 -p tcp -m multiport --dports 22,80,443,1880 -j ACCEPT

  # C-05A: DPI L7 Modbus/TCP -> Lecturas (FC 01,02,03,04) permitidas desde subred L2
  iptables -A OT_PURDUE_L7 -s 10.10.2.0/24 -d $PLC_MODBUS_IP -p tcp --dport 502 -m u32 --u32 '0>>22&0x3C@12>>26&0x3C@4&0xFF000000=0x01000000,0x02000000,0x03000000,0x04000000' -j ACCEPT

  # C-05B: DPI L7 Modbus/TCP -> Escrituras (FC 05,06,15,16) SOLO desde HMI autorizado (10.10.2.10)
  iptables -A OT_PURDUE_L7 -s $HMI_IP -d $PLC_MODBUS_IP -p tcp --dport 502 -m u32 --u32 '0>>22&0x3C@12>>26&0x3C@4&0xFF000000=0x05000000,0x06000000,0x0F000000,0x10000000' -j ACCEPT

  # C-05C: Bloquear y loguear escrituras Modbus desde cualquier otro origen de L2
  iptables -A OT_PURDUE_L7 -s 10.10.2.0/24 -d $PLC_MODBUS_IP -p tcp --dport 502 -j LOG --log-prefix 'PURDUE-DROP-MODBUS-WRITE: '
  iptables -A OT_PURDUE_L7 -s 10.10.2.0/24 -d $PLC_MODBUS_IP -p tcp --dport 502 -j DROP

  # C-06 / C-07: Conductos OPC UA (TCP 4840) y Siemens S7comm (TCP 102) desde HMI hacia PLC Multiprotocolo
  iptables -A OT_PURDUE_L7 -s $HMI_IP -d $PLC_MULTI_IP -p tcp -m multiport --dports 4840,102 -j ACCEPT

  # C-08: Zona SIS (10.10.0.10) -> Solo lectura Modbus FC 03 desde HMI; bloqueo total de escritura
  iptables -A OT_PURDUE_L7 -s $HMI_IP -d $SIS_IP -p tcp --dport 502 -m u32 --u32 '0>>22&0x3C@12>>26&0x3C@4&0xFF000000=0x03000000' -j ACCEPT
  iptables -A OT_PURDUE_L7 -d 10.10.0.0/24 -j LOG --log-prefix 'PURDUE-DROP-SIS: '
  iptables -A OT_PURDUE_L7 -d 10.10.0.0/24 -j DROP
"
echo "[FW-PRO] Reglas aplicadas correctamente."
