#!/usr/bin/env python3
import socket, subprocess, threading

HOSTNAME = "RTR-PURDUE-2811"
VERSION = "12.4(24)T8"

def run(cmd):
    try:
        return subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return ""

def show_ip_int_brief():
    out = run("ip -4 -br addr")
    mapping = {
        "eth0": "FastEthernet0/0.10",
        "eth1": "FastEthernet0/0.20",
        "eth2": "FastEthernet0/0.30",
        "eth3": "FastEthernet0/0.40",
    }
    lines = ["Interface              IP-Address      OK? Method Status                Protocol"]
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[0] in mapping:
            ip = parts[2].split("/")[0]
            lines.append(f"{mapping[parts[0]]:<22} {ip:<15} YES manual up                    up")
    return "\n".join(lines)

def show_ip_route():
    return (
        "Codes: C - connected, S - static\n"
        "C    10.10.10.0/24 is directly connected, FastEthernet0/0.10 (PURDUE-N1)\n"
        "C    10.10.20.0/24 is directly connected, FastEthernet0/0.20 (PURDUE-N2)\n"
        "C    10.10.30.0/24 is directly connected, FastEthernet0/0.30 (PURDUE-DMZ)\n"
        "C    10.10.40.0/24 is directly connected, FastEthernet0/0.40 (PURDUE-IT)"
    )

def show_acl():
    fw = run("iptables-nft -L FORWARD -n -v")
    lines = ["Extended IP access list PURDUE_IEC62443_ACL (mapeado en vivo a iptables-nft):"]
    seq = 10
    for l in fw.splitlines()[2:]:
        if l.strip():
            lines.append(f"  {seq} {l.strip()}")
            seq += 10
    return "\n".join(lines)

def handle_client(conn):
    mode = "user"
    def send(s):
        conn.sendall((s + "\r\n").encode())
    send(f"\nCisco IOS Software, 2800 Software (C2800NM-ADVENTERPRISEK9-M), Version {VERSION}")
    send("cisco 2811 (revision 53.51) with 249856K/12288K bytes of memory.\n")
    while True:
        p = f"{HOSTNAME}> " if mode == "user" else f"{HOSTNAME}# "
        conn.sendall(p.encode())
        data = conn.recv(1024)
        if not data:
            break
        cmd = data.decode(errors="ignore").strip().lower()
        if cmd in ("exit", "quit"):
            if mode == "priv": mode = "user"
            else: break
        elif mode == "user":
            if cmd in ("en", "enable"): mode = "priv"
            else: send("% Privilege required (use 'enable').")
        else:
            if cmd.startswith("show ip int"): send(show_ip_int_brief())
            elif cmd.startswith("show ip route"): send(show_ip_route())
            elif cmd.startswith("show access") or cmd.startswith("show acl"): send(show_acl())
            elif cmd.startswith("show ver"):
                send(f"Cisco 2811 ISR · IOS {VERSION} · 4 subinterfaces Purdue · iptables-nft activo")
            elif cmd in ("wr", "write memory", "copy run start"):
                send("Building configuration...\n[OK] Reglas sincronizadas con backup_gemelo_estable/gw_purdue_fw.rules")
            else:
                send("% Comandos disponibles: show ip interface brief | show ip route | show access-lists | show version | wr")
    conn.close()

def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", 2324))
    srv.listen(10)
    print("[Cisco 2811] CLI IOS escuchando en TCP/2324 (RTR-PURDUE-2811)")
    while True:
        c, _ = srv.accept()
        threading.Thread(target=handle_client, args=(c,), daemon=True).start()

if __name__ == "__main__":
    main()
