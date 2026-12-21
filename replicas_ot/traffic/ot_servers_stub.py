#!/usr/bin/env python3
"""
Listeners ligeros TCP/UDP para completar handshakes de Industria 4.0:
  - OPC UA      TCP/4840  (responde ACK mínimo)
  - EtherNet/IP TCP/44818 (responde RegisterSession)
  - MQTT        TCP/1883  (responde CONNACK)
  - PROFINET CM UDP/34964 (recibe tramas cíclicas)
"""
import socket, struct, threading

def tcp_echo_reply(port, reply_bytes, name):
    try:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("0.0.0.0", port))
        srv.listen(16)
        print(f"[OT-STUB] {name} escuchando en TCP/{port}", flush=True)
        while True:
            conn, _ = srv.accept()
            try:
                data = conn.recv(512)
                if data and reply_bytes:
                    conn.sendall(reply_bytes)
            except Exception:
                pass
            finally:
                conn.close()
    except Exception as e:
        print(f"[OT-STUB] {name} no iniciado en TCP/{port}: {e}", flush=True)

def udp_sink(port, name):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("0.0.0.0", port))
        print(f"[OT-STUB] {name} escuchando en UDP/{port}", flush=True)
        while True:
            s.recvfrom(1024)
    except Exception as e:
        print(f"[OT-STUB] {name} no iniciado en UDP/{port}: {e}", flush=True)

# Respuestas mínimas válidas de protocolo
opcua_ack = b"ACKF" + struct.pack("<IIIIII", 28, 0, 65536, 65536, 0, 0)
enip_ok   = struct.pack("<HHII8sIHH", 0x0065, 4, 1, 0, b"\x00"*8, 0, 1, 0)
mqtt_ack  = bytes([0x20, 0x02, 0x00, 0x00])  # CONNACK Accepted

threading.Thread(target=tcp_echo_reply, args=(4840, opcua_ack, "OPC-UA"), daemon=True).start()
threading.Thread(target=tcp_echo_reply, args=(44818, enip_ok, "EtherNet/IP"), daemon=True).start()
threading.Thread(target=tcp_echo_reply, args=(1883, mqtt_ack, "MQTT"), daemon=True).start()
threading.Thread(target=udp_sink, args=(34964, "PROFINET-UDP"), daemon=True).start()

threading.Event().wait()
