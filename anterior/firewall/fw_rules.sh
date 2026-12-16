#!/bin/sh
set -e

sysctl -w net.ipv4.ip_forward=1 >/dev/null

iptables -F FORWARD
iptables -P FORWARD DROP

# Permitir respuestas de conexiones ya establecidas
iptables -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Nivel 2 (HMI 10.10.20.10) -> Nivel 1 (PLC 10.10.10.10) en Modbus TCP (502)
iptables -A FORWARD -s 10.10.20.10 -d 10.10.10.10 -p tcp --dport 502 -j ACCEPT

# Nivel 4 (Inventario 10.10.40.10) -> ICMP (ping) hacia L1, L2 y DMZ para diagnóstico
iptables -A FORWARD -s 10.10.40.10 -d 10.10.10.0/24 -p icmp -j ACCEPT
iptables -A FORWARD -s 10.10.40.10 -d 10.10.20.0/24 -p icmp -j ACCEPT
iptables -A FORWARD -s 10.10.40.10 -d 10.10.30.0/24 -p icmp -j ACCEPT

# Permitir a Suricata (10.10.30.50) alcanzar puertos internos si se audita desde DMZ
iptables -A FORWARD -s 10.10.30.50 -d 10.10.10.0/24 -p icmp -j ACCEPT

# Bloquear y registrar todo lo demás entre subredes
iptables -A FORWARD -j LOG --log-prefix "FW_DROP: " --log-level 4
iptables -A FORWARD -j DROP

echo "Firewall Purdue aplicado correctamente."
