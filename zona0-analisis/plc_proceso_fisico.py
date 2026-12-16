#!/usr/bin/env python3
import json
import math
import socket
import struct
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REGISTROS = [52, 75, 24, 0]
LOCK = threading.Lock()
DEFENSE_ACTIVE = False
BLOCKED_COUNT = 0
AUTHORIZED_READERS = {"10.10.10.15", "10.10.10.20"}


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
    global BLOCKED_COUNT
    src_ip = addr[0]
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
                    if DEFENSE_ACTIVE and src_ip not in AUTHORIZED_READERS:
                        BLOCKED_COUNT += 1
                        payload = bytes([uid, 0x83, 0x01])
                        conn.sendall(struct.pack(">HHH", tid, 0, len(payload)) + payload)
                        continue
                    start_addr, count = struct.unpack(">HH", data[8:12])
                    vals = [REGISTROS[i] if i < len(REGISTROS) else 0 for i in range(start_addr, start_addr + count)]
                    payload = bytes([uid, 0x03, len(vals) * 2]) + struct.pack(f">{len(vals)}H", *vals)
                    conn.sendall(struct.pack(">HHH", tid, 0, len(payload)) + payload)

                elif fc == 0x06:
                    if DEFENSE_ACTIVE:
                        BLOCKED_COUNT += 1
                        print(f"[IPS BLOQUEO] Escritura Modbus FC06 rechazada desde {src_ip}", flush=True)
                        payload = bytes([uid, 0x86, 0x01])
                        conn.sendall(struct.pack(">HHH", tid, 0, len(payload)) + payload)
                        continue
                    reg_addr, reg_val = struct.unpack(">HH", data[8:12])
                    if reg_addr < len(REGISTROS):
                        print(f"[MODBUS WRITE] {src_ip} -> Reg[{reg_addr}] = {reg_val}", flush=True)
                        REGISTROS[reg_addr] = reg_val
                    conn.sendall(data)

                elif fc == 0x08:
                    if DEFENSE_ACTIVE:
                        BLOCKED_COUNT += 1
                        print(f"[IPS BLOQUEO] Diagnostico Modbus FC08 rechazado desde {src_ip}", flush=True)
                        payload = bytes([uid, 0x88, 0x01])
                        conn.sendall(struct.pack(">HHH", tid, 0, len(payload)) + payload)
                        continue
                    conn.sendall(data)

                else:
                    payload = bytes([uid, fc | 0x80, 0x01])
                    conn.sendall(struct.pack(">HHH", tid, 0, len(payload)) + payload)
    except Exception:
        pass
    finally:
        conn.close()


def handle_opcua(conn, addr):
    global BLOCKED_COUNT
    src_ip = addr[0]
    try:
        data = conn.recv(1024)
        if len(data) >= 8 and data[:3] == b"HEL":
            with LOCK:
                activo = DEFENSE_ACTIVE
                if activo:
                    BLOCKED_COUNT += 1
            if activo:
                print(f"[IPS BLOQUEO] Handshake OPC UA anonimo rechazado desde {src_ip}", flush=True)
                err_body = struct.pack("<II", 0x80020000, 0)
                conn.sendall(b"ERRF" + struct.pack("<I", 8 + len(err_body)) + err_body)
            else:
                ack_body = struct.pack("<IIIII", 0, 65536, 65536, 16777216, 0)
                conn.sendall(b"ACKF" + struct.pack("<I", 8 + len(ack_body)) + ack_body)
    except Exception:
        pass
    finally:
        conn.close()


def handle_s7comm(conn, addr):
    global BLOCKED_COUNT
    src_ip = addr[0]
    try:
        data = conn.recv(1024)
        if len(data) >= 7 and data[0] == 0x03 and data[1] == 0x00 and data[5] == 0xE0:
            with LOCK:
                activo = DEFENSE_ACTIVE
                if activo:
                    BLOCKED_COUNT += 1
            if activo:
                print(f"[IPS BLOQUEO] Peticion S7comm COTP CR rechazada desde {src_ip}", flush=True)
                cotp_dr = bytes([0x06, 0x80]) + data[6:8] + bytes([0x00, 0x01, 0x00])
                conn.sendall(bytes([0x03, 0x00]) + struct.pack(">H", 4 + len(cotp_dr)) + cotp_dr)
            else:
                cotp_cc = bytes([0x06, 0xD0]) + data[6:8] + bytes([0x00, 0x01, 0x00])
                conn.sendall(bytes([0x03, 0x00]) + struct.pack(">H", 4 + len(cotp_cc)) + cotp_cc)
    except Exception:
        pass
    finally:
        conn.close()


class ControlHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, obj, code=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/status":
            with LOCK:
                self._send_json({
                    "defense_active": DEFENSE_ACTIVE,
                    "blocked_count": BLOCKED_COUNT,
                    "registers": list(REGISTROS),
                })
        else:
            self._send_json({"ok": False}, 404)

    def do_POST(self):
        global DEFENSE_ACTIVE, REGISTROS
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
        with LOCK:
            if self.path == "/defense":
                DEFENSE_ACTIVE = bool(data.get("enabled", False))
                print(f"[IPS ESTADO] Defensa Activa = {DEFENSE_ACTIVE}", flush=True)
            elif self.path == "/reset":
                REGISTROS = [52, 75, 24, 0]
                print("[PLC ZONA 0] Registros fisicos restaurados", flush=True)
            self._send_json({
                "defense_active": DEFENSE_ACTIVE,
                "blocked_count": BLOCKED_COUNT,
                "registers": list(REGISTROS),
            })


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
    threading.Thread(target=listen_port, args=(102, handle_s7comm), daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", 9090), ControlHandler).serve_forever()
