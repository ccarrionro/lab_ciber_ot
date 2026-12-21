#!/usr/bin/env python3
import json, os, socket, threading, datetime

CFG_FILE = "/tmp/cisco_2950_startup.json"

DEFAULT_CFG = {
    "hostname": "SW-OT-N1-2950",
    "version": "12.1(22)EA14",
    "model": "WS-C2950-24",
    "vlans": {
        "1": {"name": "default", "status": "active", "ports": ["Fa0/21", "Fa0/22", "Fa0/23"]},
        "10": {"name": "OT_CONTROL_PLC", "status": "active", "ports": ["Fa0/1", "Fa0/2", "Fa0/3", "Fa0/4"]},
        "20": {"name": "OT_HMI_EWS", "status": "active", "ports": ["Fa0/5", "Fa0/6"]},
        "99": {"name": "OT_MGMT", "status": "active", "ports": []}
    },
    "trunks": {
        "Fa0/24": {"encapsulation": "802.1q", "native": 1, "allowed": "10,20,99", "peer": "RTR-PURDUE-2811 (10.10.10.254)"}
    },
    "mgmt_ip": "10.10.10.2/24"
}

def load_cfg():
    if os.path.exists(CFG_FILE):
        with open(CFG_FILE, "r") as f:
            return json.load(f)
    return json.loads(json.dumps(DEFAULT_CFG))

def save_cfg(cfg):
    with open(CFG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)

cfg = load_cfg()

def show_vlan(c):
    lines = [
        "VLAN Name                             Status    Ports",
        "---- -------------------------------- --------- -------------------------------"
    ]
    for vid in sorted(c["vlans"].keys(), key=lambda x: int(x)):
        v = c["vlans"][vid]
        ports = ", ".join(v["ports"])
        lines.append(f"{vid:<4} {v['name']:<32} {v['status']:<9} {ports}")
    return "\n".join(lines)

def show_trunk(c):
    lines = [
        "Port        Mode         Encapsulation  Status        Native vlan",
    ]
    for p, t in c["trunks"].items():
        lines.append(f"{p:<11} on           {t['encapsulation']:<14} trunking      {t['native']}")
    lines.append("\nPort        Vlans allowed on trunk")
    for p, t in c["trunks"].items():
        lines.append(f"{p:<11} {t['allowed']}")
    return "\n".join(lines)

def show_run(c):
    lines = [
        "Building configuration...\n",
        f"version {c['version']}",
        f"hostname {c['hostname']}",
        "!"
    ]
    for vid, v in sorted(c["vlans"].items(), key=lambda x: int(x[0])):
        if vid != "1":
            lines.append(f"vlan {vid}\n name {v['name']}")
    lines.append("!")
    for p, t in c["trunks"].items():
        lines.append(f"interface {p}\n switchport trunk allowed vlan {t['allowed']}\n switchport mode trunk")
    lines.append("!\ninterface Vlan99")
    lines.append(f" ip address {c['mgmt_ip'].split('/')[0]} 255.255.255.0\n no shutdown\n!\nend")
    return "\n".join(lines)

def show_cdp(c):
    return (
        "Capability Codes: R - Router, T - Trans Bridge, B - Source Route Bridge\n"
        "Device ID        Local Intrfce     Holdtme    Capability  Platform  Port ID\n"
        "RTR-PURDUE-2811  Fas 0/24           142          R S      2811      Fas 0/0\n"
        "n1-plc-sim       Fas 0/1            165           H       S7-1200   X1 P1"
    )

def handle_client(conn):
    mode = "user"  # user, priv, config, if
    cur_if = None
    def send(s):
        conn.sendall((s + "\r\n").encode())
    def prompt():
        h = cfg["hostname"]
        if mode == "user": return f"{h}> "
        if mode == "priv": return f"{h}# "
        if mode == "config": return f"{h}(config)# "
        return f"{h}(config-if)# "

    send(f"\nCisco IOS Software, C2950 Software (C2950-I6Q4L2-M), Version {cfg['version']}")
    send("Copyright (c) 1986-2007 by Cisco Systems, Inc.\n")
    buf = ""
    while True:
        conn.sendall(prompt().encode())
        data = conn.recv(1024)
        if not data:
            break
        cmd = data.decode(errors="ignore").strip()
        if not cmd:
            continue
        low = cmd.lower()
        if low in ("exit", "quit"):
            if mode == "if": mode = "config"
            elif mode == "config": mode = "priv"
            elif mode == "priv": mode = "user"
            else: break
        elif mode == "user":
            if low in ("en", "enable"): mode = "priv"
            elif low.startswith("show ver"): send(f"Cisco {cfg['model']} ({cfg['version']}) up")
            else: send("% Invalid input detected or privilege required.")
        elif mode == "priv":
            if low in ("conf t", "configure terminal"): mode = "config"
            elif low.startswith("show vlan"): send(show_vlan(cfg))
            elif low.startswith("show int") and "trunk" in low: send(show_trunk(cfg))
            elif low.startswith("show run"): send(show_run(cfg))
            elif low.startswith("show cdp"): send(show_cdp(cfg))
            elif low.startswith("copy run"):
                save_cfg(cfg)
                send("Destination filename [startup-config]? [OK]")
            elif low.startswith("show ver"):
                send(f"Cisco IOS Software, C2950 Software, Version {cfg['version']}\nModel number: {cfg['model']}\nProcessor board ID FOC1024Z0OT")
            else:
                send("% Unknown command.")
        elif mode == "config":
            if low.startswith("hostname "):
                cfg["hostname"] = cmd.split()[1]
            elif low.startswith("vlan "):
                vid = cmd.split()[1]
                cfg["vlans"].setdefault(vid, {"name": f"VLAN{vid}", "status": "active", "ports": []})
            elif low.startswith("interface "):
                cur_if = cmd.split()[1]
                mode = "if"
            else:
                send("% Command applied in lab simulation.")
        elif mode == "if":
            if low.startswith("switchport access vlan "):
                vid = cmd.split()[-1]
                cfg["vlans"].setdefault(vid, {"name": f"VLAN{vid}", "status": "active", "ports": []})
                for v in cfg["vlans"].values():
                    if cur_if in v["ports"]: v["ports"].remove(cur_if)
                cfg["vlans"][vid]["ports"].append(cur_if)
                send(f"[IOS] {cur_if} asignado a VLAN {vid}")
            elif low == "end":
                mode = "priv"
    conn.close()

def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", 2323))
    srv.listen(10)
    print("[Cisco 2950] CLI IOS escuchando en TCP/2323 (SW-OT-N1-2950)")
    while True:
        c, _ = srv.accept()
        threading.Thread(target=handle_client, args=(c,), daemon=True).start()

if __name__ == "__main__":
    main()
