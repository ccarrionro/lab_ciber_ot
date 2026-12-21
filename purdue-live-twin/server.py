
def _z0_live_traffic():
    _ps = _subp.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True, timeout=3)
    _running = set(_ps.stdout.splitlines()) if _ps.returncode == 0 else set()
    def _is_up(name):
        return name in _running

    sens  = _is_up("z0-sensores-sim")
    act   = _is_up("z0-actuadores-sim")
    sw    = _is_up("n1-sw-industrial")
    plc   = _is_up("n1-plc-sim")
    plc2  = _is_up("n1-plc-linea1")
    hmi   = _is_up("n2-hmi-sim")
    fuxa  = _is_up("n2-fuxa-hmi")
    fw    = _is_up("gw-purdue-fw")
    scada = _is_up("n3-nodered-scada")

    flows = []
    # Zona 0 <-> Switch <-> PLC (L1/L2)
    if sw and plc:
        if sens:
            flows.append({"src": "z0-sensores-sim", "dst": "n1-sw-industrial", "proto": "Modbus/TCP :502 (FC06)"})
            flows.append({"src": "n1-sw-industrial", "dst": "n1-plc-sim", "proto": "PROFINET UDP/34964"})
        if act:
            flows.append({"src": "n1-plc-sim", "dst": "n1-sw-industrial", "proto": "PROFINET DCP 0x8892"})
            flows.append({"src": "n1-sw-industrial", "dst": "z0-actuadores-sim", "proto": "Modbus/TCP :502 (FC03/06)"})
    # Nivel 2 -> Firewall -> Nivel 1
    if fw and plc and (hmi or fuxa):
        src_n2 = "n2-hmi-sim" if hmi else "n2-fuxa-hmi"
        flows.append({"src": src_n2, "dst": "n1-plc-sim", "proto": "S7comm TCP/102"})
        flows.append({"src": src_n2, "dst": "n1-plc-sim", "proto": "OPC UA TCP/4840"})
        if plc2:
            flows.append({"src": src_n2, "dst": "n1-plc-linea1", "proto": "EtherNet/IP TCP/44818"})
    # Zona 0 / Nivel 3 (IIoT / SCADA)
    if scada and fw:
        if sens:
            flows.append({"src": "z0-sensores-sim", "dst": "n3-nodered-scada", "proto": "MQTT TCP/1883"})
        if plc:
            flows.append({"src": "n3-nodered-scada", "dst": "n1-plc-sim", "proto": "Modbus/TCP :502 (Poll)"})
        if fuxa:
            flows.append({"src": "n3-nodered-scada", "dst": "n2-fuxa-hmi", "proto": "HTTP/REST :1881"})

    all_nodes = [
        "z0-sensores-sim", "z0-actuadores-sim", "z0-celda-proceso",
        "n1-plc-sim", "n1-sw-industrial", "n1-plc-linea1",
        "n2-hmi-sim", "n2-fuxa-hmi", "n2-hmi-estacion1", "n2-eng-workstation",
        "gw-purdue-fw", "n3-nodered-scada", "n3-historian-sim", "n3-historian",
        "n3-uptime-kuma", "n3-jump-host", "n4-erp-mes", "n4-admin-it"
    ]
    states = {n: _is_up(n) for n in all_nodes}
    return {
        "sensores": sens, "actuadores": act, "switch": sw, "plc": plc,
        "hmi": (hmi or fuxa), "scada": scada, "fw": fw, "flows": flows,
        "states": states
    }

# --- CONTROL ON/OFF DE CONTENEDORES OT ---
import subprocess as _subp

_PROTECTED = {"purdue-live-twin"}
_ALL_LAB_NODES = [
    "n1-sw-industrial", "n1-plc-sim", "n1-plc-linea1",
    "z0-celda-proceso", "z0-sensores-sim", "z0-actuadores-sim",
    "n2-hmi-sim", "n2-fuxa-hmi", "n2-hmi-estacion1", "n2-eng-workstation",
    "gw-purdue-fw",
    "n3-nodered-scada", "n3-historian-sim", "n3-historian", "n3-jump-host", "n3-uptime-kuma",
    "n4-erp-mes", "n4-admin-it"
]

_POST_START_HOOKS = {
    "n1-sw-industrial": "pgrep -f ios_2950_cli.py >/dev/null || (command -v python3 >/dev/null && python3 /tmp/ios_2950_cli.py > /tmp/ios_2950.log 2>&1)",
    "gw-purdue-fw":     "pgrep -f ios_2811_cli.py >/dev/null || (command -v python3 >/dev/null && python3 /tmp/ios_2811_cli.py > /tmp/ios_2811.log 2>&1)",
    "n1-plc-sim":       "pgrep -f s7_1200_server.py >/dev/null || (command -v python3 >/dev/null && python3 /tmp/s7_1200_server.py > /tmp/s7_1200.log 2>&1)",
    "z0-sensores-sim":  "pgrep -f ot_traffic_gen.py >/dev/null || (command -v python3 >/dev/null && python3 /tmp/ot_traffic_gen.py sensores > /tmp/ot_gen.log 2>&1)",
    "z0-actuadores-sim":"pgrep -f ot_traffic_gen.py >/dev/null || (command -v python3 >/dev/null && python3 /tmp/ot_traffic_gen.py actuadores > /tmp/ot_gen.log 2>&1)",
    "n2-hmi-sim":       "pgrep -f ot_traffic_gen.py >/dev/null || (command -v python3 >/dev/null && python3 /tmp/ot_traffic_gen.py hmi > /tmp/ot_gen.log 2>&1)",
    "n3-nodered-scada": "pgrep -f ot_traffic_gen.py >/dev/null || (command -v python3 >/dev/null && python3 /tmp/ot_traffic_gen.py scada > /tmp/ot_gen.log 2>&1)",
}

def _docker_ctrl(action, target):
    if action not in ("start", "stop", "restart"):
        return f"[ERROR] Acción no válida: {action}"
    if target == "ALL":
        targets = [c for c in _ALL_LAB_NODES if c not in _PROTECTED]
    else:
        if target in _PROTECTED:
            return "[BLOQUEADO] No se puede detener purdue-live-twin desde el propio panel."
        targets = [target]
    results = []
    for t in targets:
        try:
            r = _subp.run(["docker", action, t], capture_output=True, text=True, timeout=15)
            if r.returncode == 0:
                results.append(f"[OK] {action.upper()} -> {t}")
                # Relanzar automáticamente los demonios de las réplicas OT tras START/RESTART
                if action in ("start", "restart") and t in _POST_START_HOOKS:
                    import time as _t
                    _t.sleep(1.5)
                    hook_cmd = _POST_START_HOOKS[t]
                    hr = _subp.run(["docker", "exec", "-d", t, "sh", "-c", hook_cmd], capture_output=True, text=True, timeout=10)
                    if hr.returncode == 0:
                        results.append(f"  └─ [AUTO] Réplica relanzada en {t}")
                    else:
                        results.append(f"  └─ [WARN] No se pudo relanzar réplica en {t}: {hr.stderr.strip()}")
            else:
                results.append(f"[ERR] {t}: {r.stderr.strip()}")
        except Exception as e:
            results.append(f"[ERR] {t}: {e}")
    return "\n".join(results)


# --- API INTERACTIVA DE REPLICAS OT (CISCO 2950 / 2811 / S7-1200) ---
import socket as _sock, struct as _struct
from urllib.parse import urlparse, parse_qs

def _query_ios_cli(host, port, command):
    try:
        with _sock.create_connection((host, port), timeout=2.5) as s:
            s.settimeout(1.2)
            try: s.recv(2048)
            except Exception: pass
            import time as _t
            for _line in ("enable", command, "exit"):
                s.sendall((_line + "\n").encode())
                _t.sleep(0.12)
            chunks = []
            while True:
                try:
                    data = s.recv(4096)
                    if not data: break
                    chunks.append(data)
                except Exception:
                    break
            return b"".join(chunks).decode(errors="ignore").strip()
    except Exception as e:
        return f"[ERROR] No se pudo conectar a {host}:{port} -> {e}"

def _query_s7_1200(action, value=None):
    host = "10.10.10.11"
    s7_ok = False
    try:
        with _sock.create_connection((host, 102), timeout=1.5):
            s7_ok = True
    except Exception:
        s7_ok = False
    try:
        if action == "write_hr4" and value is not None:
            val = max(0, min(65535, int(value)))
            pdu = _struct.pack(">BHH", 0x06, 0x0004, val)
            mbap = _struct.pack(">HHHB", 701, 0, len(pdu) + 1, 1)
            with _sock.create_connection((host, 502), timeout=2.0) as s:
                s.sendall(mbap + pdu)
                s.recv(64)
            msg = f"[OK] Escritura aplicada: HR4 (DB1.DBW8) = {val}\n"
        else:
            msg = ""
        pdu_r = _struct.pack(">BHH", 0x03, 0x0000, 0x0005)
        mbap_r = _struct.pack(">HHHB", 702, 0, len(pdu_r) + 1, 1)
        with _sock.create_connection((host, 502), timeout=2.0) as s:
            s.sendall(mbap_r + pdu_r)
            res = s.recv(64)
            hrs = _struct.unpack(">5H", res[9:19]) if len(res) >= 19 else ()
        return (
            f"{msg}"
            f"CPU: SIMATIC S7-1200 (CPU 1214C DC/DC/DC)\n"
            f"S7comm (TCP/102): {'ONLINE' if s7_ok else 'OFFLINE'}\n"
            f"Modbus (TCP/502): ONLINE\n"
            f"-----------------------------------------\n"
            f"Mapa sincronizado DB1 <-> Holding Registers:\n"
            f"  DB1.DBW0 (HR0): {hrs[0] if len(hrs)>0 else '?'}\n"
            f"  DB1.DBW2 (HR1): {hrs[1] if len(hrs)>1 else '?'}\n"
            f"  DB1.DBW4 (HR2): {hrs[2] if len(hrs)>2 else '?'}\n"
            f"  DB1.DBW6 (HR3): {hrs[3] if len(hrs)>3 else '?'}\n"
            f"  DB1.DBW8 (HR4): {hrs[4] if len(hrs)>4 else '?'}  <-- Consigna"
        )
    except Exception as e:
        return f"[ERROR] S7-1200 ({host}) -> {e}\nS7comm (TCP/102): {'ONLINE' if s7_ok else 'OFFLINE'}"

#!/usr/bin/env python3
import json
import os
import re
import subprocess
import threading
import time
from collections import deque
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = 8090
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

INVENTORY = [
    {"id": "n4-erp-mes", "name": "n4-erp-mes", "zone": "N4", "ip": "10.10.40.10", "role": "ERP / MES Corporativo", "port": "-"},
    {"id": "n4-admin-it", "name": "n4-admin-it", "zone": "N4", "ip": "10.10.40.20", "role": "Admin IT Corporativo", "port": "-"},
    {"id": "n3-nodered-scada", "name": "n3-nodered-scada", "zone": "N3", "ip": "10.10.30.12", "role": "SCADA Concentrador", "port": "HTTP :1880"},
    {"id": "n3-historian-sim", "name": "n3-historian-sim", "zone": "N3", "ip": "10.10.30.11", "role": "Historiador API/Web", "port": "HTTP :8082"},
    {"id": "n3-uptime-kuma", "name": "n3-uptime-kuma", "zone": "N3", "ip": "10.10.30.30", "role": "Monitorización SOC/OT", "port": "HTTP :3001"},
    {"id": "n3-historian", "name": "n3-historian", "zone": "N3", "ip": "10.10.30.10", "role": "Nodo Base Historian", "port": "-"},
    {"id": "n3-jump-host", "name": "n3-jump-host", "zone": "N3", "ip": "10.10.30.20", "role": "Bastión Acceso Remoto", "port": "SSH :22"},
    {"id": "n2-fuxa-hmi", "name": "n2-fuxa-hmi", "zone": "N2", "ip": "10.10.20.12", "role": "HMI SCADA FUXA", "port": "HTTP :1881"},
    {"id": "n2-hmi-sim", "name": "n2-hmi-sim", "zone": "N2", "ip": "10.10.20.11", "role": "Simulador HMI Local", "port": "HTTP :8081"},
    {"id": "n2-hmi-estacion1", "name": "n2-hmi-estacion1", "zone": "N2", "ip": "10.10.20.10", "role": "Estación Operador 1", "port": "-"},
    {"id": "n2-eng-workstation", "name": "n2-eng-workstation", "zone": "N2", "ip": "10.10.20.20", "role": "Estación Ingeniería", "port": "-"},
    {"id": "n1-sw-industrial", "name": "n1-sw-industrial", "zone": "N1", "ip": "10.10.10.2", "role": "Switch Industrial L2", "port": "Trunk L1/Z0"},
    {"id": "n1-plc-sim", "name": "n1-plc-sim", "zone": "N1", "ip": "10.10.10.11", "role": "PLC Proceso Principal", "port": "Modbus :502"},
    {"id": "n1-plc-linea1", "name": "n1-plc-linea1", "zone": "N1", "ip": "10.10.10.10", "role": "PLC Línea 1", "port": "-"},
    {"id": "z0-celda-proceso", "name": "z0-celda-proceso", "zone": "Z0", "ip": "10.10.10.5", "role": "Celda Física Proceso", "port": "Campo"},
    {"id": "z0-sensores-sim", "name": "z0-sensores-sim", "zone": "Z0", "ip": "10.10.10.15", "role": "Sensores Planta (LT/PT)", "port": "I/O Campo"},
    {"id": "z0-actuadores-sim", "name": "z0-actuadores-sim", "zone": "Z0", "ip": "10.10.10.16", "role": "Actuadores / Válvulas", "port": "I/O Campo"},
    {"id": "gw-purdue-fw", "name": "gw-purdue-fw", "zone": "GW", "ip": "10.10.10-40.254", "role": "Firewall / Router Zonas", "port": "4 Subredes"}
]

IFACE_MAP = {
    "eth0": {"zone": "N1", "label": "N1/Z0 (10.10.10.254)"},
    "eth1": {"zone": "N2", "label": "N2 HMI (10.10.20.254)"},
    "eth2": {"zone": "N3", "label": "N3 DMZ (10.10.30.254)"},
    "eth3": {"zone": "N4", "label": "N4 IT (10.10.40.254)"}
}

state_lock = threading.Lock()
shared_state = {
    "timestamp": "",
    "nodes": {},
    "interfaces": {},
    "fw_rules": [],
    "packets": [],
    "zone_activity": {"N1": 0, "N2": 0, "N3": 0, "N4": 0, "Z0": 0}
}

packet_buffer = deque(maxlen=40)
prev_net_dev = {}
prev_net_time = time.time()


def run_cmd(cmd, timeout=3):
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return res.returncode, res.stdout
    except Exception:
        return 1, ""


def classify_packet(src, dst, info):
    endpoints = f"{src} {dst}"
    if ".502" in endpoints:
        return "MODBUS-TCP"
    if ".1880" in endpoints:
        return "SCADA-1880"
    if ".1881" in endpoints:
        return "FUXA-1881"
    if ".8082" in endpoints:
        return "HISTORIAN-8082"
    if ".8081" in endpoints:
        return "HMI-8081"
    if ".3001" in endpoints:
        return "KUMA-3001"
    if "ICMP" in info:
        return "ICMP"
    return "TCP/IP"


def ip_to_zone(addr):
    if addr.startswith("10.10.10.5") or addr.startswith("10.10.10.15") or addr.startswith("10.10.10.16"):
        return "Z0"
    if addr.startswith("10.10.10."):
        return "N1"
    if addr.startswith("10.10.20."):
        return "N2"
    if addr.startswith("10.10.30."):
        return "N3"
    if addr.startswith("10.10.40."):
        return "N4"
    return "EXT"


def sniffer_worker():
    pkt_re = re.compile(r"^(\d{2}:\d{2}:\d{2}\.\d+)\s+(\S+)\s+(In|Out)\s+IP\s+([^\s>]+)\s+>\s+([^:]+):\s*(.*)$")
    while True:
        run_cmd(["docker", "exec", "gw-purdue-fw", "sh", "-c", "command -v tcpdump >/dev/null || apk add -q tcpdump"], timeout=15)
        try:
            proc = subprocess.Popen(
                ["docker", "exec", "gw-purdue-fw", "tcpdump", "-l", "-nn", "-i", "any", "-q", "ip and net 10.10.0.0/16"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1
            )
            for line in proc.stdout:
                m = pkt_re.match(line.strip())
                if not m:
                    continue
                ts, iface, direction, src, dst, info = m.groups()
                if direction != "In":
                    continue
                proto = classify_packet(src, dst, info)
                src_zone = ip_to_zone(src)
                dst_zone = ip_to_zone(dst)
                with state_lock:
                    packet_buffer.appendleft({
                        "time": ts[:11],
                        "iface": iface,
                        "src": src,
                        "dst": dst,
                        "src_zone": src_zone,
                        "dst_zone": dst_zone,
                        "proto": proto,
                        "info": info[:60],
                        "epoch": time.time()
                    })
            proc.wait(timeout=2)
        except Exception:
            time.sleep(2)


def collector_worker():
    global prev_net_dev, prev_net_time
    while True:
        now = time.time()
        dt = max(now - prev_net_time, 0.5)

        # 1. Estado de contenedores Docker
        rc, out = run_cmd(["docker", "ps", "-a", "--format", "{{.Names}}|{{.State}}|{{.Status}}"])
        docker_map = {}
        if rc == 0:
            for line in out.strip().splitlines():
                parts = line.split("|", 2)
                if len(parts) == 3:
                    docker_map[parts[0]] = {"state": parts[1], "status": parts[2]}

        nodes_payload = {}
        for item in INVENTORY:
            info = docker_map.get(item["id"], {"state": "missing", "status": "No desplegado"})
            active = info["state"] == "running"
            nodes_payload[item["id"]] = {
                **item,
                "active": active,
                "status_text": info["status"]
            }

        # 2. Métricas de red de gw-purdue-fw (/proc/net/dev)
        iface_stats = {}
        curr_net_dev = {}
        if nodes_payload.get("gw-purdue-fw", {}).get("active"):
            rc_net, out_net = run_cmd(["docker", "exec", "gw-purdue-fw", "cat", "/proc/net/dev"])
            if rc_net == 0:
                for line in out_net.splitlines():
                    if ":" not in line:
                        continue
                    iface, data = line.split(":", 1)
                    iface = iface.strip()
                    if iface not in IFACE_MAP:
                        continue
                    cols = data.split()
                    rx_b, rx_p = int(cols[0]), int(cols[1])
                    tx_b, tx_p = int(cols[8]), int(cols[9])
                    curr_net_dev[iface] = (rx_b, rx_p, tx_b, tx_p)
                    if iface in prev_net_dev:
                        prx_b, prx_p, ptx_b, ptx_p = prev_net_dev[iface]
                        bps = max(0, ((rx_b - prx_b) + (tx_b - ptx_b)) / dt)
                        pps = max(0.0, ((rx_p - prx_p) + (tx_p - ptx_p)) / dt)
                    else:
                        bps, pps = 0, 0.0
                    iface_stats[iface] = {
                        **IFACE_MAP[iface],
                        "kbps": round((bps * 8) / 1000, 1),
                        "pps": round(pps, 1),
                        "total_pkts": rx_p + tx_p
                    }
        prev_net_dev = curr_net_dev
        prev_net_time = now

        # 3. Contadores de reglas de filtrado en gw-purdue-fw
        fw_rules = []
        if nodes_payload.get("gw-purdue-fw", {}).get("active"):
            rc_fw, out_fw = run_cmd(["docker", "exec", "gw-purdue-fw", "iptables-nft", "-L", "FORWARD", "-n", "-v"])
            if rc_fw == 0:
                for line in out_fw.splitlines()[2:]:
                    cols = line.split()
                    if len(cols) >= 9:
                        fw_rules.append({
                            "pkts": cols[0],
                            "bytes": cols[1],
                            "target": cols[2],
                            "prot": cols[3],
                            "src": cols[7],
                            "dst": cols[8],
                            "extra": " ".join(cols[9:])
                        })

        with state_lock:
            recent_pkts = list(packet_buffer)
            zone_hits = {"N1": 0, "N2": 0, "N3": 0, "N4": 0, "Z0": 0}
            for p in recent_pkts:
                if now - p["epoch"] <= 4.0:
                    if p["src_zone"] in zone_hits:
                        zone_hits[p["src_zone"]] += 1
                    if p["dst_zone"] in zone_hits:
                        zone_hits[p["dst_zone"]] += 1

            shared_state["timestamp"] = time.strftime("%H:%M:%S")
            shared_state["nodes"] = nodes_payload
            shared_state["interfaces"] = iface_stats
            shared_state["fw_rules"] = fw_rules
            shared_state["packets"] = recent_pkts[:25]
            shared_state["zone_activity"] = zone_hits

        time.sleep(1.5)


class TwinHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def log_message(self, format, *args):
        pass

    def do_GET(self):

        parsed = urlparse(self.path)
        
        
        if parsed.path == "/api/z0/traffic":
            body = json.dumps(_z0_live_traffic()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/docker/control":
            qs = parse_qs(parsed.query)
            action = qs.get("action", [""])[0]
            target = qs.get("target", [""])[0]
            out = _docker_ctrl(action, target)
            body = json.dumps({"action": action, "target": target, "output": out}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/replica/exec":
            qs = parse_qs(parsed.query)
            dev = qs.get("device", [""])[0]
            cmd = qs.get("cmd", [""])[0]
            val = qs.get("val", [None])[0]
            if dev == "cisco2950":
                out = _query_ios_cli("10.10.10.2", 2323, cmd or "show vlan brief")
            elif dev == "cisco2811":
                out = _query_ios_cli("10.10.10.254", 2324, cmd or "show ip interface brief")
            elif dev == "s71200":
                out = _query_s7_1200(cmd or "read", val)
            else:
                out = "Dispositivo no soportado."
            body = json.dumps({"device": dev, "output": out}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/api/state":
            with state_lock:
                body = json.dumps(shared_state).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            if self.path == "/":
                self.path = "/index.html"
            super().do_GET()


if __name__ == "__main__":
    threading.Thread(target=collector_worker, daemon=True).start()
    threading.Thread(target=sniffer_worker, daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), TwinHandler)
    print(f"Gemelo Digital OT en tiempo real activo en http://localhost:{PORT}")
    server.serve_forever()
