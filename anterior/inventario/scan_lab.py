#!/usr/bin/env python3
import json
import socket
import subprocess
from datetime import datetime, timezone

ACTIVOS = [
    {"nombre": "sw-industrial-l1", "nivel": "L1", "ip": "10.10.10.2", "puertos": [502]},
    {"nombre": "plc-linea1", "nivel": "L1", "ip": "10.10.10.10", "puertos": [502]},
    {"nombre": "fw-industrial-l1", "nivel": "FW", "ip": "10.10.10.254", "puertos": []},
    {"nombre": "hmi-grafica", "nivel": "L2", "ip": "10.10.20.10", "puertos": [8080]},
    {"nombre": "fw-industrial-l2", "nivel": "FW", "ip": "10.10.20.254", "puertos": []},
    {"nombre": "suricata-ot", "nivel": "DMZ", "ip": "10.10.30.50", "puertos": []},
    {"nombre": "fw-industrial-dmz", "nivel": "FW", "ip": "10.10.30.254", "puertos": []},
    {"nombre": "inventario-ot", "nivel": "IT/L4", "ip": "10.10.40.10", "puertos": []},
    {"nombre": "fw-industrial-it", "nivel": "FW", "ip": "10.10.40.254", "puertos": []},
]


def ping_host(ip: str) -> bool:
    res = subprocess.run(
        ["ping", "-c", "1", "-W", "1", ip],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return res.returncode == 0


def check_tcp(ip: str, port: int) -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.5)
    try:
        code = s.connect_ex((ip, port))
        if code == 0:
            return "OPEN"
        return f"BLOCKED_OR_CLOSED({code})"
    except OSError as exc:
        return f"UNREACHABLE({exc.errno})"
    finally:
        s.close()


def main() -> None:
    reporte = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "origen": "inventario-ot (10.10.40.11)",
        "activos": [],
    }

    for item in ACTIVOS:
        icmp_ok = ping_host(item["ip"])
        ports_status = {str(p): check_tcp(item["ip"], p) for p in item["puertos"]}
        entry = {**item, "icmp_reach": icmp_ok, "tcp_ports": ports_status}
        reporte["activos"].append(entry)
        print(
            f"{item['nivel']:5} | {item['nombre']:18} | {item['ip']:15} | "
            f"ICMP={str(icmp_ok):5} | TCP={ports_status}"
        )

    with open("/app/logs/inventario_red.json", "w", encoding="utf-8") as f:
        json.dump(reporte, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
