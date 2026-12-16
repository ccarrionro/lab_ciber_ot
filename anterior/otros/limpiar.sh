cat << 'EOF' > docker-compose.yaml
services:
  ot-firewall:
    image: alpine:latest
    container_name: ot-firewall
    cap_add:
      - NET_ADMIN
    sysctls:
      - net.ipv4.ip_forward=1
    command: >
      sh -c "apk add --no-cache iptables tcpdump &&
      iptables -P FORWARD DROP &&
      iptables -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT &&
      iptables -A FORWARD -s 10.10.20.0/24 -d 10.10.10.10 -p tcp --dport 502 -j ACCEPT &&
      iptables -A FORWARD -s 10.10.40.0/24 -d 10.10.35.0/24 -p tcp --dport 22 -j ACCEPT &&
      iptables -t nat -A PREROUTING -s 10.10.20.0/24 -d 10.10.20.254 -p tcp --dport 502 -j DNAT --to-destination 10.10.10.10:502 &&
      iptables -t nat -A POSTROUTING -d 10.10.10.10 -p tcp --dport 502 -j MASQUERADE &&
      tail -f /dev/null"
    networks:
      net_l1_plc:
        ipv4_address: 10.10.10.254
      net_l2_scada:
        ipv4_address: 10.10.20.254
      net_l3_soc:
        ipv4_address: 10.10.30.254
      net_l35_dmz:
        ipv4_address: 10.10.35.254
      net_l4_it:
        ipv4_address: 10.10.40.254

  openplc-l1:
    image: python:3.12-slim
    container_name: openplc-l1
    command: >
      sh -c "pip install -q pymodbus==3.6.9 &&
      python3 -c 'from pymodbus.server import StartTcpServer;
      from pymodbus.datastore import ModbusSequentialDataBlock, ModbusSlaveContext, ModbusServerContext;
      store = ModbusSequentialDataBlock(0, [10,20,30,40,50]+[0]*95);
      slave = ModbusSlaveContext(co=ModbusSequentialDataBlock(0, [0]*100), hr=store);
      context = ModbusServerContext(slaves=slave, single=True);
      print(\"PLC Modbus TCP activo en 0.0.0.0:502\", flush=True);
      StartTcpServer(context=context, address=(\"0.0.0.0\", 502))'"
    networks:
      net_l1_plc:
        ipv4_address: 10.10.10.10

  hmi-l2:
    image: python:3.12-slim
    container_name: hmi-l2
    command: >
      sh -c "pip install -q pymodbus==3.6.9 && tail -f /dev/null"
    networks:
      net_l2_scada:
        ipv4_address: 10.10.20.10

  suricata-l3:
    image: jasonish/suricata:latest
    container_name: suricata-l3
    network_mode: "service:ot-firewall"
    cap_add:
      - NET_ADMIN
      - NET_RAW
    volumes:
      - ./suricata/rules:/var/lib/suricata/rules
      - ./suricata/logs:/var/log/suricata
    command: ["-i", "eth0", "-v"]

networks:
  net_l1_plc:
    driver: bridge
    ipam:
      config:
        - subnet: 10.10.10.0/24
  net_l2_scada:
    driver: bridge
    ipam:
      config:
        - subnet: 10.10.20.0/24
  net_l3_soc:
    driver: bridge
    ipam:
      config:
        - subnet: 10.10.30.0/24
  net_l35_dmz:
    driver: bridge
    ipam:
      config:
        - subnet: 10.10.35.0/24
  net_l4_it:
    driver: bridge
    ipam:
      config:
        - subnet: 10.10.40.0/24
EOF
docker compose down && docker compose up -d