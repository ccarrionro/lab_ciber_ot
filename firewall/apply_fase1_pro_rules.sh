#!/usr/bin/env bash
set -euo pipefail

FW_CONTAINER="gw-purdue-fw"
HMI_IP="10.10.20.10"
PLC_MODBUS_IP="10.10.10.10"
PLC_MULTI_IP="10.10.10.50"
SIS_IP="10.10.50.10"
BASTION_IP="10.10.30.50"

echo "[FW-PRO] Verificando herramientas y aplicando reglas DPI L7, SIS y SRA en $FW_CONTAINER..."

docker exec -u 0 "$FW_CONTAINER" sh -c "
  # Instalar iptables si el contenedor base Alpine no lo incluye
  command -v iptables >/dev/null 2>&1 || apk add --no-cache iptables >/dev/null

  # Comprobar estado de IP forwarding
  IP_FWD=\$(cat /proc/sys/net/ipv4/ip_forward 2>/dev/null || echo 0)
  echo \"[FW-PRO] net.ipv4.ip_forward = \$IP_FWD\"

  iptables -N OT_PURDUE_L7 2>/dev/null || iptables -F OT_PURDUE_L7
  iptables -D FORWARD -j OT_PURDUE_L7 2>/dev/null || true
  iptables -I FORWARD 1 -j OT_PURDUE_L7

  # C-00: Trafico stateful establecido
  iptables -A OT_PURDUE_L7 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

  # C-01: IT (10.10.40.0/24) -> Bastion SRA en IDMZ (10.10.30.50) solo SSH/HTTPS
  iptables -A OT_PURDUE_L7 -s 10.10.40.0/24 -d $BASTION_IP -p tcp -m multiport --dports 22,443 -j ACCEPT

  # C-02: Bloqueo estricto IT -> L2 / L1 / SIS
  iptables -A OT_PURDUE_L7 -s 10.10.40.0/24 -d 10.10.20.0/24 -j LOG --log-prefix 'PURDUE-DROP-IT-L2: '
  iptables -A OT_PURDUE_L7 -s 10.10.40.0/24 -d 10.10.20.0/24 -j DROP
  iptables -A OT_PURDUE_L7 -s 10.10.40.0/24 -d 10.10.10.0/24 -j LOG --log-prefix 'PURDUE-DROP-IT-L1: '
  iptables -A OT_PURDUE_L7 -s 10.10.40.0/24 -d 10.10.10.0/24 -j DROP
  iptables -A OT_PURDUE_L7 -s 10.10.40.0/24 -d 10.10.50.0/24 -j LOG --log-prefix 'PURDUE-DROP-IT-SIS: '
  iptables -A OT_PURDUE_L7 -s 10.10.40.0/24 -d 10.10.50.0/24 -j DROP

  # C-03: Bastion SRA (IDMZ) -> L2 (Administracion controlada)
  iptables -A OT_PURDUE_L7 -s $BASTION_IP -d 10.10.20.0/24 -p tcp -m multiport --dports 22,80,443,1880 -j ACCEPT

  if iptables -m u32 --help >/dev/null 2>&1; then
    echo '[FW-PRO] Modo DPI L7 activo mediante modulo u32.'
    iptables -A OT_PURDUE_L7 -s 10.10.20.0/24 -d $PLC_MODBUS_IP -p tcp --dport 502 -m u32 --u32 '0>>22&0x3C@12>>26&0x3C@4&0xFF000000=0x01000000,0x02000000,0x03000000,0x04000000' -j ACCEPT
    iptables -A OT_PURDUE_L7 -s $HMI_IP -d $PLC_MODBUS_IP -p tcp --dport 502 -m u32 --u32 '0>>22&0x3C@12>>26&0x3C@4&0xFF000000=0x05000000,0x06000000,0x0F000000,0x10000000' -j ACCEPT
    iptables -A OT_PURDUE_L7 -s $HMI_IP -d $SIS_IP -p tcp --dport 502 -m u32 --u32 '0>>22&0x3C@12>>26&0x3C@4&0xFF000000=0x03000000' -j ACCEPT
  elif iptables -m string --help >/dev/null 2>&1; then
    echo '[FW-PRO] Modo DPI L7 activo mediante modulo xt_string (MBAP + Function Code).'
    iptables -A OT_PURDUE_L7 -s 10.10.20.0/24 -d $PLC_MODBUS_IP -p tcp --dport 502 -m string --algo bm --from 40 --to 68 --hex-string '|000000060103|' -j ACCEPT
    iptables -A OT_PURDUE_L7 -s $HMI_IP -d $PLC_MODBUS_IP -p tcp --dport 502 -m string --algo bm --from 40 --to 68 --hex-string '|000000060106|' -j ACCEPT
    iptables -A OT_PURDUE_L7 -s $HMI_IP -d $SIS_IP -p tcp --dport 502 -m string --algo bm --from 40 --to 68 --hex-string '|000000060103|' -j ACCEPT
  else
    echo '[FW-PRO] Aplicando filtrado L4 estricto por IP/puerto.'
    iptables -A OT_PURDUE_L7 -s $HMI_IP -d $PLC_MODBUS_IP -p tcp --dport 502 -j ACCEPT
    iptables -A OT_PURDUE_L7 -s $HMI_IP -d $SIS_IP -p tcp --dport 502 -j ACCEPT
  fi

  iptables -A OT_PURDUE_L7 -s 10.10.20.0/24 -d $PLC_MODBUS_IP -p tcp --dport 502 -j LOG --log-prefix 'PURDUE-DROP-MODBUS-WRITE: '
  iptables -A OT_PURDUE_L7 -s 10.10.20.0/24 -d $PLC_MODBUS_IP -p tcp --dport 502 -j DROP

  # C-06 / C-07: Conductos OPC UA (TCP 4840) y Siemens S7comm (TCP 102) desde HMI hacia PLC Multiprotocolo
  iptables -A OT_PURDUE_L7 -s $HMI_IP -d $PLC_MULTI_IP -p tcp -m multiport --dports 4840,102 -j ACCEPT

  # Cierre residual Zona SIS
  iptables -A OT_PURDUE_L7 -d 10.10.50.0/24 -j LOG --log-prefix 'PURDUE-DROP-SIS: '
  iptables -A OT_PURDUE_L7 -d 10.10.50.0/24 -j DROP
"
echo "[FW-PRO] Reglas aplicadas correctamente."
