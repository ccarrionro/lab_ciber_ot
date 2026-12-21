#!/usr/bin/env python3
"""Réplica Siemens S7-1200 CPU 1214C (S7comm TCP/102) sincronizada con Modbus TCP/502."""
import ctypes, socket, struct, time
import snap7

try:
    from snap7.type import SrvArea
except ImportError:
    from snap7.server import SrvArea

PLC_HOST = "127.0.0.1"
MODBUS_PORT = 502

def read_modbus_hr():
    try:
        pdu = struct.pack(">BHH", 0x03, 0x0000, 0x0005)
        mbap = struct.pack(">HHHB", 900, 0, len(pdu) + 1, 1)
        with socket.create_connection((PLC_HOST, MODBUS_PORT), timeout=1.5) as s:
            s.sendall(mbap + pdu)
            res = s.recv(64)
            if len(res) >= 19:
                return struct.unpack(">5H", res[9:19])
    except Exception:
        pass
    return None

def main():
    server = snap7.server.Server()
    db1 = (ctypes.c_ubyte * 64)()
    pe = (ctypes.c_ubyte * 16)()
    pa = (ctypes.c_ubyte * 16)()
    mk = (ctypes.c_ubyte * 16)()

    server.register_area(SrvArea.DB, 1, db1)
    server.register_area(SrvArea.PE, 0, pe)
    server.register_area(SrvArea.PA, 0, pa)
    server.register_area(SrvArea.MK, 0, mk)

    server.start(tcp_port=102)
    print("[S7-1200] CPU 1214C DC/DC/DC escuchando S7comm en TCP/102 (DB1 sincronizado con Modbus :502)", flush=True)

    try:
        while True:
            hrs = read_modbus_hr()
            if hrs:
                packed = struct.pack(">5H", *hrs)
                for i, b in enumerate(packed):
                    db1[i] = b
            time.sleep(2)
    except KeyboardInterrupt:
        server.stop()
        server.destroy()

if __name__ == "__main__":
    main()
