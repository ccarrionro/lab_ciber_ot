#!/usr/bin/env python3
"""Simulador continuo de actuadores (Z0) leyendo HR4 y actualizando HR3."""
import socket, struct, time

PLC_IP, PLC_PORT = "10.10.10.11", 502

def read_hr(addr, count, tx_id):
    pdu = struct.pack(">BHH", 0x03, addr, count)
    mbap = struct.pack(">HHHB", tx_id, 0, len(pdu) + 1, 1)
    with socket.create_connection((PLC_IP, PLC_PORT), timeout=1.5) as s:
        s.sendall(mbap + pdu)
        res = s.recv(64)
        return struct.unpack(f">{count}H", res[9:9 + 2 * count]) if len(res) >= 9 + 2 * count else None

def write_hr(addr, val, tx_id):
    pdu = struct.pack(">BHH", 0x06, addr, val & 0xFFFF)
    mbap = struct.pack(">HHHB", tx_id, 0, len(pdu) + 1, 1)
    with socket.create_connection((PLC_IP, PLC_PORT), timeout=1.5) as s:
        s.sendall(mbap + pdu)
        s.recv(64)

tx = 100
while True:
    try:
        vals = read_hr(4, 1, tx); tx = (tx + 1) % 65535
        if vals:
            consigna = vals[0]
            # Simula válvula/motor respondiendo a la consigna HR4
            estado_actuador = 1 if consigna > 50 else 0
            write_hr(3, estado_actuador, tx); tx = (tx + 1) % 65535
    except Exception:
        pass
    time.sleep(2.0)
