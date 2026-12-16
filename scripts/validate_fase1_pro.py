#!/usr/bin/env python3
"""
Validacion de Fase 1 Reforzada:
1. Handshake OPC UA (HEL -> ACK) en TCP 4840
2. Handshake Siemens S7comm / COTP (CR -> CC) en TCP 102
3. Zona SIS (10.10.0.10): lectura FC 03 permitida y bloqueo de escritura
"""

import socket
import struct
import sys


def check_opcua(host="10.10.1.20", port=4840):
    hel_body = struct.pack("<IIIII", 0, 65536, 65536, 16777216, 0) + b"\x00\x00\x00\x00"
    hel_pkt = b"HELF" + struct.pack("<I", 8 + len(hel_body)) + hel_body
    with socket.create_connection((host, port), timeout=3.0) as s:
        s.sendall(hel_pkt)
        resp = s.recv(1024)
        return resp.startswith(b"ACKF")


def check_s7comm(host="10.10.1.20", port=102):
    # TPKT + COTP Connection Request (CR)
    cotp_cr = bytes([0x11, 0xE0, 0x00, 0x00, 0x00, 0x01, 0x00, 0xC1, 0x02, 0x01, 0x00, 0xC2, 0x02, 0x01, 0x02, 0xC0, 0x01, 0x0A])
    tpkt = bytes([0x03, 0x00]) + struct.pack(">H", 4 + len(cotp_cr))
    with socket.create_connection((host, port), timeout=3.0) as s:
        s.sendall(tpkt + cotp_cr)
        resp = s.recv(1024)
        return len(resp) >= 6 and resp[0] == 0x03 and resp[5] == 0xD0


def check_sis_read_only(host="10.10.0.10", port=502):
    # Lectura FC 03 debe funcionar
    read_pdu = struct.pack(">HHHBBHH", 1, 0, 6, 1, 0x03, 0, 2)
    with socket.create_connection((host, port), timeout=3.0) as s:
        s.sendall(read_pdu)
        r_resp = s.recv(256)
        read_ok = len(r_resp) >= 9 and r_resp[7] == 0x03

    # Escritura FC 06 debe quedar bloqueada (timeout o excepcion)
    write_pdu = struct.pack(">HHHBBHH", 2, 0, 6, 1, 0x06, 0, 99)
    write_blocked = False
    try:
        with socket.create_connection((host, port), timeout=2.0) as s:
            s.sendall(write_pdu)
            w_resp = s.recv(256)
            if not w_resp or (len(w_resp) >= 8 and (w_resp[7] & 0x80)):
                write_blocked = True
    except Exception:
        write_blocked = True

    return read_ok, write_blocked


if __name__ == "__main__":
    ok_opc = check_opcua()
    print(f"[{'PASS' if ok_opc else 'FAIL'}] Conducto C-06 OPC UA (TCP 4840 HEL/ACK): {ok_opc}")

    ok_s7 = check_s7comm()
    print(f"[{'PASS' if ok_s7 else 'FAIL'}] Conducto C-07 Siemens S7comm (TCP 102 COTP CR/CC): {ok_s7}")

    sis_r, sis_w_blocked = check_sis_read_only()
    print(f"[{'PASS' if (sis_r and sis_w_blocked) else 'FAIL'}] Conducto C-08 Zona SIS (Lectura={sis_r}, Escritura Bloqueada={sis_w_blocked})")

    if not (ok_opc and ok_s7 and sis_r and sis_w_blocked):
        sys.exit(1)
