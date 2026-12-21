#!/usr/bin/env python3
"""Simulador continuo de sensores (Z0) escribiendo HR0..HR2 en n1-plc-sim."""
import random, socket, struct, time

PLC_IP, PLC_PORT = "10.10.10.11", 502

def write_hr(addr, val, tx_id):
    pdu = struct.pack(">BHH", 0x06, addr, val & 0xFFFF)
    mbap = struct.pack(">HHHB", tx_id, 0, len(pdu) + 1, 1)
    with socket.create_connection((PLC_IP, PLC_PORT), timeout=1.5) as s:
        s.sendall(mbap + pdu)
        s.recv(64)

tx = 1
while True:
    try:
        temp = random.randint(110, 125)
        pres = random.randint(20, 26)
        caud = random.randint(85, 96)
        write_hr(0, temp, tx); tx = (tx + 1) % 65535
        write_hr(1, pres, tx); tx = (tx + 1) % 65535
        write_hr(2, caud, tx); tx = (tx + 1) % 65535
    except Exception:
        pass
    time.sleep(1.5)
