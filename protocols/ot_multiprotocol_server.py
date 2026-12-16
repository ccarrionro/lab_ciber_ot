#!/usr/bin/env python3
"""
Simulador ligero de protocolos industriales para Fase 1 (lab_ciber_ot):
- OPC UA (TCP 4840): Responde a mensajes Hello (HEL) con Acknowledge (ACK) binario OPC UA.
- Siemens S7comm (TCP 102): Responde a TPKT + COTP Connection Request (CR) con Connection Confirm (CC).
- Modbus/TCP (TCP 502): Responde a lectura FC 03 y rechaza escritura si opera en modo SIS.
"""

import argparse
import socket
import struct
import threading


def handle_opcua(conn, addr):
    try:
        data = conn.recv(1024)
        # Mensaje OPC UA Hello ("HEL" + "F") -> Responder Acknowledge ("ACK" + "F")
        if len(data) >= 8 and data[:3] == b"HEL":
            ack_body = struct.pack("<IIIII", 0, 65536, 65536, 16777216, 0)
            ack_header = b"ACKF" + struct.pack("<I", 8 + len(ack_body))
            conn.sendall(ack_header + ack_body)
    except Exception:
        pass
    finally:
        conn.close()


def handle_s7comm(conn, addr):
    try:
        data = conn.recv(1024)
        # TPKT (0x03 0x00) + COTP Connection Request (0xE0) -> Responder COTP Connection Confirm (0xD0)
        if len(data) >= 7 and data[0] == 0x03 and data[1] == 0x00 and data[5] == 0xE0:
            src_ref = data[6:8]
            cotp_cc = bytes([0x06, 0xD0]) + src_ref + bytes([0x00, 0x01, 0x00])
            tpkt = bytes([0x03, 0x00]) + struct.pack(">H", 4 + len(cotp_cc))
            conn.sendall(tpkt + cotp_cc)
    except Exception:
        pass
    finally:
        conn.close()


def handle_modbus(conn, addr, read_only_sis=False):
    try:
        while True:
            data = conn.recv(1024)
            if not data or len(data) < 8:
                break
            tid, pid, length, uid, fc = struct.unpack(">HHHBB", data[:8])
            if pid != 0:
                break
            # FC 03: Read Holding Registers (devuelve 2 registros simulados: 100, 200)
            if fc == 0x03:
                payload = bytes([uid, 0x03, 0x04]) + struct.pack(">HH", 100, 200)
                resp = struct.pack(">HHH", tid, 0, len(payload)) + payload
                conn.sendall(resp)
            # FC 06: Write Single Register
            elif fc == 0x06:
                if read_only_sis:
                    # Excepcion Modbus 0x01 (Illegal Function) si SIS recibe escritura
                    payload = bytes([uid, fc | 0x80, 0x01])
                    resp = struct.pack(">HHH", tid, 0, len(payload)) + payload
                    conn.sendall(resp)
                else:
                    conn.sendall(data)
            else:
                payload = bytes([uid, fc | 0x80, 0x01])
                resp = struct.pack(">HHH", tid, 0, len(payload)) + payload
                conn.sendall(resp)
    except Exception:
        pass
    finally:
        conn.close()


def start_listener(port, handler):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(16)
    print(f"[OT-SIM] Escuchando en 0.0.0.0:{port}")
    while True:
        conn, addr = srv.accept()
        threading.Thread(target=handler, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["multiprotocol", "sis"], default="multiprotocol")
    args = parser.parse_args()

    if args.mode == "sis":
        start_listener(502, lambda c, a: handle_modbus(c, a, read_only_sis=True))
    else:
        t1 = threading.Thread(target=start_listener, args=(4840, handle_opcua), daemon=True)
        t2 = threading.Thread(target=start_listener, args=(102, handle_s7comm), daemon=True)
        t1.start()
        t2.start()
        t1.join()
