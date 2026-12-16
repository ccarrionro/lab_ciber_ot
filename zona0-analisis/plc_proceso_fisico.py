#!/usr/bin/env python3
import math
import socket
import struct
import threading
import time

# [0]: Nivel tanque (%), [1]: Temperatura (C), [2]: Presion (x10 bar), [3]: Valvula alivio (0/1)
REGISTROS = [52, 75, 24, 0]
LOCK = threading.Lock()


def ciclo_fisico():
    t = 0
    while True:
        time.sleep(1)
        t += 1
        with LOCK:
            if REGISTROS[1] < 120:
                REGISTROS[0] = 55 + int(8 * math.sin(t / 10.0))
                REGISTROS[1] = 76 + int(5 * math.cos(t / 12.0))
                REGISTROS[2] = 24 + int(3 * math.sin(t / 8.0))
            else:
                REGISTROS[2] = min(99, REGISTROS[2] + 4)
                print(f"[ALERTA FISICA] Temp={REGISTROS[1]}C | Presion={REGISTROS[2]/10.0}bar", flush=True)


def handle_modbus(conn, addr):
    try:
        while True:
            data = conn.recv(1024)
            if not data or len(data) < 8:
                break
            tid, pid, length, uid, fc = struct.unpack(">HHHBB", data[:8])
            if pid != 0:
                break
            with LOCK:
                if fc == 0x03:
                    start_addr, count = struct.unpack(">HH", data[8:12])
                    vals = [REGISTROS[i] if i < len(REGISTROS) else 0 for i in range(start_addr, start_addr + count)]
                    payload = bytes([uid, 0x03, len(vals) * 2]) + struct.pack(f">{len(vals)}H", *vals)
                    conn.sendall(struct.pack(">HHH", tid, 0, len(payload)) + payload)
                elif fc == 0x06:
                    reg_addr, reg_val = struct.unpack(">HH", data[8:12])
                    if reg_addr < len(REGISTROS):
                        print(f"[MODBUS WRITE] {addr[0]} -> Reg[{reg_addr}] = {reg_val}", flush=True)
                        REGISTROS[reg_addr] = reg_val
                    conn.sendall(data)
                elif fc == 0x08:
                    print(f"[MODBUS DIAG FC08] Recibido desde {addr[0]}", flush=True)
                    conn.sendall(data)
                else:
                    payload = bytes([uid, fc | 0x80, 0x01])
                    conn.sendall(struct.pack(">HHH", tid, 0, len(payload)) + payload)
    except Exception:
        pass
    finally:
        conn.close()


def handle_opcua(conn, addr):
    try:
        data = conn.recv(1024)
        if len(data) >= 8 and data[:3] == b"HEL":
            print(f"[OPC UA] Sesion anonima HEL desde {addr[0]}", flush=True)
            ack_body = struct.pack("<IIIII", 0, 65536, 65536, 16777216, 0)
            conn.sendall(b"ACKF" + struct.pack("<I", 8 + len(ack_body)) + ack_body)
    except Exception:
        pass
    finally:
        conn.close()


def handle_s7comm(conn, addr):
    try:
        data = conn.recv(1024)
        if len(data) >= 7 and data[0] == 0x03 and data[1] == 0x00 and data[5] == 0xE0:
            print(f"[S7COMM] Peticion COTP CR desde {addr[0]}", flush=True)
            cotp_cc = bytes([0x06, 0xD0]) + data[6:8] + bytes([0x00, 0x01, 0x00])
            conn.sendall(bytes([0x03, 0x00]) + struct.pack(">H", 4 + len(cotp_cc)) + cotp_cc)
    except Exception:
        pass
    finally:
        conn.close()


def listen_port(port, handler):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", port))
    srv.listen(16)
    print(f"[PLC ZONA 0] Escuchando en TCP {port}", flush=True)
    while True:
        conn, addr = srv.accept()
        threading.Thread(target=handler, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    threading.Thread(target=ciclo_fisico, daemon=True).start()
    threading.Thread(target=listen_port, args=(502, handle_modbus), daemon=True).start()
    threading.Thread(target=listen_port, args=(4840, handle_opcua), daemon=True).start()
    listen_port(102, handle_s7comm)
