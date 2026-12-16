#!/usr/bin/env python3
import socket
import struct
import time

PLC_IP = "10.10.10.10"
tid = 0

while True:
    try:
        tid = (tid + 1) % 65000
        frame = struct.pack(">HHHBBHH", tid, 0, 6, 1, 0x03, 0, 4)
        with socket.create_connection((PLC_IP, 502), timeout=2.0) as s:
            s.sendall(frame)
            resp = s.recv(256)
            if len(resp) >= 17:
                nivel, temp, pres, valv = struct.unpack(">HHHH", resp[9:17])
                print(f"[NORMAL FC03] Nivel={nivel}% | Temp={temp}C | Presion={pres/10.0}bar | Valvula={valv}", flush=True)
    except Exception:
        pass
    time.sleep(2)
