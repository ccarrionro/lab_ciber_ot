#!/usr/bin/env python3
"""
Generador automático de tráfico industrial Industria 4.0:
  - Modbus/TCP  (TCP/502)
  - S7comm      (TCP/102)
  - OPC UA      (TCP/4840)
  - EtherNet/IP (TCP/44818)
  - MQTT        (TCP/1883)
  - PROFINET    (UDP/34964 y L2 EtherType 0x8892 si hay permisos raw)
Uso: python3 ot_traffic_gen.py <rol>
  Roles: sensores | actuadores | hmi | scada
"""
import os
import random
import socket
import struct
import sys
import time

ROLE = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get("OT_ROLE", "sensores")).lower()
PLC_IP = "10.10.10.11"
PLC2_IP = "10.10.10.12"
SCADA_IP = "10.10.30.12"


def send_modbus_write(host, addr, val, tx_id):
    pdu = struct.pack(">BHH", 0x06, addr, val & 0xFFFF)
    mbap = struct.pack(">HHHB", tx_id, 0, len(pdu) + 1, 1)
    with socket.create_connection((host, 502), timeout=1.0) as s:
        s.sendall(mbap + pdu)
        s.recv(64)


def send_modbus_read(host, addr, count, tx_id):
    pdu = struct.pack(">BHH", 0x03, addr, count)
    mbap = struct.pack(">HHHB", tx_id, 0, len(pdu) + 1, 1)
    with socket.create_connection((host, 502), timeout=1.0) as s:
        s.sendall(mbap + pdu)
        s.recv(64)


def send_s7_cotp_cr(host):
    pkt = bytes.fromhex("0300001611e00000000100c0010ac1020100c2020101")
    with socket.create_connection((host, 102), timeout=1.0) as s:
        s.sendall(pkt)
        s.recv(64)


def send_opcua_hello(host):
    endpoint = f"opc.tcp://{host}:4840".encode()
    body = struct.pack("<IIIIII", 0, 65536, 65536, 0, 0, len(endpoint)) + endpoint
    hdr = b"HELF" + struct.pack("<I", 8 + len(body))
    with socket.create_connection((host, 4840), timeout=0.6) as s:
        s.sendall(hdr + body)
        s.recv(64)


def send_enip_register(host):
    hdr = struct.pack("<HHII8sI", 0x0065, 4, 0, 0, b"\x00" * 8, 0)
    data = struct.pack("<HH", 1, 0)
    with socket.create_connection((host, 44818), timeout=0.6) as s:
        s.sendall(hdr + data)
        s.recv(64)


def send_mqtt_connect(host):
    cid = f"ot-{ROLE}".encode()
    var = b"\x00\x04MQTT\x04\x02\x00\x3c"
    payload = struct.pack(">H", len(cid)) + cid
    rem_len = len(var) + len(payload)
    pkt = bytes([0x10, rem_len]) + var + payload
    with socket.create_connection((host, 1883), timeout=0.6) as s:
        s.sendall(pkt)
        s.recv(64)


def send_profinet_udp(host):
    payload = b"\x04\x00\x00\x00\x10\x00\x00\x00PN-IO-CYCLIC"
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(0.3)
        s.sendto(payload, (host, 34964))


def send_profinet_l2_dcp():
    try:
        s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x8892))
        s.bind(("eth0", 0))
        dst = bytes.fromhex("010ecf000000")
        src = bytes.fromhex("001b1b001200")
        ethertype = bytes.fromhex("8892")
        pn_payload = bytes.fromhex("fefe05000000000100010004ffff0000") + b"\x00" * 30
        s.send(dst + src + ethertype + pn_payload)
        s.close()
    except Exception:
        pass


def main():
    tx = 1
    while True:
        try:
            if ROLE == "sensores":
                send_modbus_write(PLC_IP, 0, random.randint(110, 125), tx)
                tx = (tx + 1) % 65535
                send_modbus_write(PLC_IP, 1, random.randint(20, 26), tx)
                tx = (tx + 1) % 65535
                send_profinet_udp(PLC_IP)
                send_profinet_l2_dcp()
                try:
                    send_mqtt_connect(SCADA_IP)
                except Exception:
                    pass
            elif ROLE == "actuadores":
                send_modbus_read(PLC_IP, 4, 1, tx)
                tx = (tx + 1) % 65535
                send_modbus_write(PLC_IP, 3, random.randint(0, 1), tx)
                tx = (tx + 1) % 65535
                send_profinet_udp(PLC_IP)
            elif ROLE == "hmi":
                send_modbus_read(PLC_IP, 0, 5, tx)
                tx = (tx + 1) % 65535
                try:
                    send_s7_cotp_cr(PLC_IP)
                except Exception:
                    pass
                try:
                    send_opcua_hello(PLC_IP)
                except Exception:
                    pass
                try:
                    send_enip_register(PLC2_IP)
                except Exception:
                    pass
            elif ROLE == "scada":
                send_modbus_read(PLC_IP, 0, 5, tx)
                tx = (tx + 1) % 65535
                try:
                    send_s7_cotp_cr(PLC_IP)
                except Exception:
                    pass
                try:
                    send_opcua_hello(PLC_IP)
                except Exception:
                    pass
                try:
                    send_mqtt_connect("127.0.0.1")
                except Exception:
                    pass
        except Exception:
            pass
        time.sleep(1.5)


if __name__ == "__main__":
    main()
