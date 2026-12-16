#!/usr/bin/env python3
import json
import re
import subprocess
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PREV_COUNTERS = {}
PREV_TS = 0.0

SUBNETS_META = [
    {"id": "purdue_it", "level": "Nivel 4 · IT", "cidr": "10.10.40.0/24", "gw": "10.10.40.254", "color": "#a855f7"},
    {"id": "purdue_dmz", "level": "Nivel 3 · DMZ OT", "cidr": "10.10.30.0/24", "gw": "10.10.30.254", "color": "#f59e0b"},
    {"id": "purdue_l2", "level": "Nivel 2 · Supervisión", "cidr": "10.10.20.0/24", "gw": "10.10.20.254", "color": "#38bdf8"},
    {"id": "purdue_l1", "level": "Nivel 1/0 · Control y Campo", "cidr": "10.10.10.0/24", "gw": "10.10.10.254", "color": "#22c55e"},
]

HTML = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>Inventario OT en Tiempo Real — Modelo Purdue</title>
  <style>
    :root { --bg:#090e1a; --panel:#111827; --card:#1e293b; --border:#334155; --text:#f1f5f9; --muted:#94a3b8; }
    * { box-sizing: border-box; }
    body { margin:0; font-family: system-ui, -apple-system, sans-serif; background:var(--bg); color:var(--text); }
    header { display:flex; justify-content:space-between; align-items:center; padding:14px 22px; background:var(--panel); border-bottom:1px solid var(--border); }
    .badge { font-family:monospace; font-size:12px; padding:5px 10px; border-radius:999px; background:#0f172a; border:1px solid #334155; color:#38bdf8; }
    .dot { display:inline-block; width:8px; height:8px; border-radius:50%; background:#22c55e; margin-right:6px; box-shadow:0 0 8px #22c55e; }
    .layout { display:grid; grid-template-columns: 1.55fr 1fr; gap:16px; padding:16px; }
    @media (max-width: 1100px) { .layout { grid-template-columns: 1fr; } }
    .panel { background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:14px; }
    h2 { margin:0 0 12px; font-size:13px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); display:flex; justify-content:space-between; }
    svg { width:100%; height:auto; background:#060a14; border-radius:10px; border:1px solid #1e293b; }
    .flow-line { stroke-dasharray: 8 6; animation: dash 1.2s linear infinite; }
    @keyframes dash { to { stroke-dashoffset: -28; } }
    table { width:100%; border-collapse:collapse; font-size:12.5px; }
    th, td { text-align:left; padding:8px 8px; border-bottom:1px solid #1e293b; }
    th { color:var(--muted); font-weight:600; font-size:11px; text-transform:uppercase; }
    .mono { font-family:monospace; }
    .st-up { color:#4ade80; font-weight:700; }
    .st-down { color:#f87171; font-weight:700; }
    .pill-net { display:inline-block; padding:2px 7px; border-radius:6px; font-size:11px; font-family:monospace; margin:1px; background:#0f172a; border:1px solid #334155; }
    .kpi-grid { display:grid; grid-template-columns: repeat(4, 1fr); gap:10px; margin-bottom:14px; }
    .kpi { background:var(--card); border:1px solid var(--border); border-radius:9px; padding:10px 12px; }
    .kpi .t { font-size:11px; color:var(--muted); }
    .kpi .v { font-size:20px; font-weight:700; font-family:monospace; margin-top:4px; color:#38bdf8; }
    .logbox { background:#060a14; border:1px solid #1e293b; border-radius:8px; padding:8px 10px; font-family:monospace; font-size:11.5px; max-height:150px; overflow-y:auto; color:#fca5a5; }
  </style>
</head>
<body>
<header>
  <div>
    <div style="font-weight:700;font-size:17px;">INVENTARIO DE RED OT EN TIEMPO REAL · MODELO PURDUE</div>
    <div style="font-size:12px;color:#94a3b8;margin-top:2px;">Descubrimiento vivo Docker + Telemetría de tráfico inter-subred en fw-industrial</div>
  </div>
  <div style="display:flex;gap:10px;align-items:center;">
    <span class="badge" id="ts"><span class="dot"></span>Actualizando...</span>
  </div>
</header>

<div class="layout">
  <div style="display:flex;flex-direction:column;gap:16px;">
    <div class="panel">
      <h2>Topología Viva por Subredes y Tráfico Inter-VLAN / Bridge <span id="fw-stat" class="mono"></span></h2>
      <svg id="topo" viewBox="0 0 860 540"></svg>
    </div>

    <div class="panel">
      <h2>Reglas Firewall (fw-industrial · FORWARD &amp; NAT) — Contadores Vivos</h2>
      <table>
        <thead>
          <tr><th>#</th><th>Acción</th><th>Prot</th><th>Origen</th><th>Destino</th><th>Pkts</th><th>Bytes</th><th>Tasa</th></tr>
        </thead>
        <tbody id="fw-rules"></tbody>
      </table>
    </div>
  </div>

  <div style="display:flex;flex-direction:column;gap:16px;">
    <div class="kpi-grid">
      <div class="kpi"><div class="t">Contenedores Activos</div><div class="v" id="k-up">0</div></div>
      <div class="kpi"><div class="t">Subredes Purdue</div><div class="v" id="k-nets">4</div></div>
      <div class="kpi"><div class="t">Tráfico FW (pkts)</div><div class="v" id="k-pkts">0</div></div>
      <div class="kpi"><div class="t">Descartes FW_DROP</div><div class="v" style="color:#f87171;" id="k-drops">0</div></div>
    </div>

    <div class="panel">
      <h2>Inventario de Nodos Descubiertos en Tiempo Real</h2>
      <table>
        <thead>
          <tr><th>Contenedor</th><th>Estado</th><th>Subred / IP</th><th>Puertos / Rol</th></tr>
        </thead>
        <tbody id="nodes-tbl"></tbody>
      </table>
    </div>

    <div class="panel">
      <h2>Sesiones Activas / Conntrack en Firewall</h2>
      <table>
        <thead>
          <tr><th>Prot</th><th>Origen → Destino</th><th>Estado</th><th>Pkts</th></tr>
        </thead>
        <tbody id="conn-tbl"></tbody>
      </table>
    </div>

    <div class="panel">
      <h2>Últimos Eventos Bloqueados (FW_DROP)</h2>
      <div class="logbox" id="drop-logs">Sin bloqueos recientes registrados.</div>
    </div>
  </div>
</div>

<script>
function fmtBytes(b) {
  if (b < 1024) return b + " B";
  if (b < 1048576) return (b/1024).toFixed(1) + " KB";
  return (b/1048576).toFixed(2) + " MB";
}

function renderTopo(data) {
  const svg = document.getElementById("topo");
  const bands = [
    { key: "purdue_it",  y: 16,  h: 98,  title: "NIVEL 4 · RED IT (10.10.40.0/24)", color: "#a855f7" },
    { key: "purdue_dmz", y: 126, h: 98,  title: "NIVEL 3 · DMZ INDUSTRIAL / IDS (10.10.30.0/24)", color: "#f59e0b" },
    { key: "purdue_l2",  y: 236, h: 98,  title: "NIVEL 2 · SUPERVISIÓN HMI (10.10.20.0/24)", color: "#38bdf8" },
    { key: "purdue_l1",  y: 346, h: 178, title: "NIVEL 1 & ZONA 0 · CONTROL PLC Y CAMPO (10.10.10.0/24)", color: "#22c55e" }
  ];

  let out = "";
  bands.forEach(b => {
    out += `<rect x="14" y="${b.y}" width="610" height="${b.h}" rx="10" fill="#0f172a" stroke="${b.color}" stroke-opacity="0.55" stroke-width="1.5"/>`;
    out += `<text x="26" y="${b.y + 20}" fill="${b.color}" font-size="11" font-weight="700" font-family="monospace">${b.title}</text>`;
  });

  // Caja central del Firewall fw-industrial a la derecha enrutando las 4 subredes
  const fw = data.containers.find(c => c.name === "fw-industrial");
  const fwUp = fw && fw.running;
  out += `<rect x="655" y="16" width="190" height="508" rx="12" fill="#111827" stroke="${fwUp ? '#ef4444' : '#64748b'}" stroke-width="2"/>`;
  out += `<text x="750" y="42" text-anchor="middle" fill="#f87171" font-size="13" font-weight="700" font-family="monospace">fw-industrial</text>`;
  out += `<text x="750" y="59" text-anchor="middle" fill="#94a3b8" font-size="10.5" font-family="monospace">Router L3 + iptables</text>`;
  out += `<text x="750" y="76" text-anchor="middle" fill="${fwUp ? '#4ade80' : '#f87171'}" font-size="10.5" font-family="monospace">${fwUp ? '● EN LÍNEA' : '● CAÍDO'}</text>`;

  const gwList = [
    { y: 65,  ip: "10.10.40.254", net: "purdue_it",  color: "#a855f7" },
    { y: 175, ip: "10.10.30.254", net: "purdue_dmz", color: "#f59e0b" },
    { y: 285, ip: "10.10.20.254", net: "purdue_l2",  color: "#38bdf8" },
    { y: 410, ip: "10.10.10.254", net: "purdue_l1",  color: "#22c55e" }
  ];

  gwList.forEach(g => {
    const netTraffic = (data.subnet_traffic && data.subnet_traffic[g.net]) || { pkts: 0, rate: 0 };
    const activeFlow = netTraffic.rate > 0;
    out += `<line x1="624" y1="${g.y}" x2="655" y2="${g.y}" stroke="${g.color}" stroke-width="${activeFlow ? 3.5 : 2}" class="${activeFlow ? 'flow-line' : ''}"/>`;
    out += `<rect x="668" y="${g.y - 22}" width="164" height="44" rx="7" fill="#1e293b" stroke="${g.color}" stroke-opacity="0.6"/>`;
    out += `<text x="750" y="${g.y - 4}" text-anchor="middle" fill="#f8fafc" font-size="11" font-family="monospace">${g.ip}</text>`;
    out += `<text x="750" y="${g.y + 12}" text-anchor="middle" fill="#94a3b8" font-size="10" font-family="monospace">${netTraffic.pkts} pkts (${netTraffic.rate.toFixed(1)} p/s)</text>`;
  });

  // Posicionar contenedores dentro de cada banda
  bands.forEach(b => {
    const members = data.containers.filter(c => c.name !== "fw-industrial" && c.nets.some(n => n.network.endsWith(b.key)));
    members.forEach((m, idx) => {
      const col = idx % 3;
      const row = Math.floor(idx / 3);
      const x = 28 + col * 194;
      const y = b.y + 30 + row * 72;
      const netInfo = m.nets.find(n => n.network.endsWith(b.key)) || m.nets[0];
      const dual = m.nets.length > 1;
      out += `<rect x="${x}" y="${y}" width="182" height="60" rx="8" fill="#1e293b" stroke="${m.running ? b.color : '#ef4444'}" stroke-width="1.5"/>`;
      out += `<circle cx="${x + 12}" cy="${y + 16}" r="4.5" fill="${m.running ? '#4ade80' : '#ef4444'}"/>`;
      out += `<text x="${x + 23}" y="${y + 20}" fill="#f8fafc" font-size="11.5" font-weight="700" font-family="monospace">${m.name}</text>`;
      out += `<text x="${x + 12}" y="${y + 37}" fill="#38bdf8" font-size="11" font-family="monospace">${netInfo ? netInfo.ip : 'sin IP'}</text>`;
      out += `<text x="${x + 12}" y="${y + 51}" fill="#94a3b8" font-size="9.5" font-family="monospace">${dual ? 'Multi-red (' + m.nets.length + ' NIC)' : m.status}</text>`;
    });
  });

  // Enlace directo HMI -> PLC si hmi-grafica está conectada a L1
  const hmiL1 = data.containers.find(c => c.name === "hmi-grafica" && c.nets.some(n => n.network.endsWith("purdue_l1")));
  if (hmiL1) {
    out += `<path d="M 118 334 L 118 376" stroke="#38bdf8" stroke-width="2.5" class="flow-line"/>`;
    out += `<text x="126" y="362" fill="#38bdf8" font-size="10" font-family="monospace">Modbus TCP :502</text>`;
  }

  svg.innerHTML = out;
}

async function refresh() {
  try {
    const r = await fetch("/api/inventory");
    const d = await r.json();
    document.getElementById("ts").innerHTML = `<span class="dot"></span>En vivo · ${d.timestamp}`;
    document.getElementById("k-up").textContent = d.containers.filter(c => c.running).length + "/" + d.containers.length;
    document.getElementById("k-pkts").textContent = d.total_fw_pkts;
    document.getElementById("k-drops").textContent = d.total_drops;
    document.getElementById("fw-stat").textContent = `ip_forward=${d.ip_forward}`;

    renderTopo(d);

    document.getElementById("nodes-tbl").innerHTML = d.containers.map(c => `
      <tr>
        <td class="mono"><b>${c.name}</b></td>
        <td class="${c.running ? 'st-up' : 'st-down'}">${c.running ? 'UP' : 'DOWN'}</td>
        <td>${c.nets.map(n => `<span class="pill-net">${n.network.replace('lab_','')}: ${n.ip}</span>`).join(" ")}</td>
        <td class="mono" style="font-size:11px;color:#94a3b8;">${c.ports || '-'}</td>
      </tr>
    `).join("");

    document.getElementById("fw-rules").innerHTML = d.fw_rules.map(r => `
      <tr>
        <td class="mono">${r.num}</td>
        <td class="mono" style="color:${r.target==='ACCEPT'?'#4ade80':(r.target==='DROP'?'#f87171':'#fbbf24')}">${r.target}</td>
        <td class="mono">${r.prot}</td>
        <td class="mono">${r.src}</td>
        <td class="mono">${r.dst}</td>
        <td class="mono">${r.pkts}</td>
        <td class="mono">${fmtBytes(r.bytes)}</td>
        <td class="mono" style="color:#38bdf8;">${r.pkt_rate.toFixed(1)} p/s</td>
      </tr>
    `).join("");

    document.getElementById("conn-tbl").innerHTML = d.conntrack.length
      ? d.conntrack.map(ct => `
          <tr>
            <td class="mono">${ct.prot}</td>
            <td class="mono">${ct.src}:${ct.sport} → ${ct.dst}:${ct.dport}</td>
            <td class="mono" style="color:#4ade80;">${ct.state}</td>
            <td class="mono">${ct.packets}</td>
          </tr>`).join("")
      : `<tr><td colspan="4" style="color:#94a3b8;">Sin flujos activos en conntrack ahora mismo.</td></tr>`;

    document.getElementById("drop-logs").innerHTML = d.drop_logs.length
      ? d.drop_logs.map(l => `<div>${l}</div>`).join("")
      : "Sin bloqueos FW_DROP recientes.";
  } catch (e) {
    document.getElementById("ts").textContent = "Error consultando telemetría";
  }
}

refresh();
setInterval(refresh, 2000);
</script>
</body>
</html>
"""


def run_cmd(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
        return p.stdout
    except Exception:
        return ""


def get_containers():
    raw = run_cmd(["docker", "ps", "-a", "--format", "{{.Names}}"])
    names = [x.strip() for x in raw.splitlines() if x.strip()]
    if not names:
        return []
    insp = run_cmd(["docker", "inspect"] + names)
    try:
        arr = json.loads(insp)
    except Exception:
        return []
    result = []
    for item in arr:
        name = item.get("Name", "").lstrip("/")
        state = item.get("State", {})
        running = bool(state.get("Running", False))
        status = state.get("Status", "unknown")
        nets = []
        for net_name, cfg in (item.get("NetworkSettings", {}).get("Networks") or {}).items():
            nets.append({
                "network": net_name,
                "ip": cfg.get("IPAddress", ""),
                "mac": cfg.get("MacAddress", ""),
            })
        ports_list = []
        for p_priv, p_pub in (item.get("NetworkSettings", {}).get("Ports") or {}).items():
            if p_pub:
                ports_list.append(f"{p_pub[0].get('HostPort')}->{p_priv}")
            else:
                ports_list.append(p_priv)
        result.append({
            "name": name,
            "running": running,
            "status": status,
            "nets": nets,
            "ports": ", ".join(ports_list),
        })
    result.sort(key=lambda x: x["name"])
    return result


def get_fw_telemetry():
    global PREV_COUNTERS, PREV_TS
    now = time.time()
    dt = max(now - PREV_TS, 0.5) if PREV_TS else 2.0

    ip_fwd = run_cmd(["docker", "exec", "fw-industrial", "cat", "/proc/sys/net/ipv4/ip_forward"]).strip() or "?"
    fwd_out = run_cmd(["docker", "exec", "fw-industrial", "iptables", "-L", "FORWARD", "-v", "-n", "-x", "--line-numbers"])
    nat_out = run_cmd(["docker", "exec", "fw-industrial", "iptables", "-t", "nat", "-L", "POSTROUTING", "-v", "-n", "-x", "--line-numbers"])

    rules = []
    total_pkts = 0
    total_drops = 0
    new_counters = {}

    for line in fwd_out.splitlines():
        parts = line.split()
        if not parts or not parts[0].isdigit():
            continue
        num = parts[0]
        pkts = int(parts[1])
        bcount = int(parts[2])
        target = parts[3]
        prot = parts[4]
        src = parts[7]
        dst = parts[8]
        extra = " ".join(parts[9:])
        key = f"FWD:{num}:{target}:{src}->{dst}:{extra}"
        prev_p = PREV_COUNTERS.get(key, pkts)
        rate = max(0.0, (pkts - prev_p) / dt)
        new_counters[key] = pkts
        total_pkts += pkts
        if target == "DROP":
            total_drops += pkts
        rules.append({
            "num": f"FWD-{num}",
            "target": target,
            "prot": prot,
            "src": src,
            "dst": f"{dst} {extra}".strip(),
            "pkts": pkts,
            "bytes": bcount,
            "pkt_rate": rate,
        })

    for line in nat_out.splitlines():
        parts = line.split()
        if not parts or not parts[0].isdigit():
            continue
        num = parts[0]
        pkts = int(parts[1])
        bcount = int(parts[2])
        target = parts[3]
        if target == "DOCKER_POSTROUTING":
            continue
        src = parts[7]
        dst = parts[8]
        key = f"NAT:{num}:{target}:{src}->{dst}"
        prev_p = PREV_COUNTERS.get(key, pkts)
        rate = max(0.0, (pkts - prev_p) / dt)
        new_counters[key] = pkts
        rules.append({
            "num": f"NAT-{num}",
            "target": target,
            "prot": parts[4],
            "src": src,
            "dst": dst,
            "pkts": pkts,
            "bytes": bcount,
            "pkt_rate": rate,
        })

    PREV_COUNTERS = new_counters
    PREV_TS = now

    subnet_traffic = {
        "purdue_it": {"pkts": 0, "rate": 0.0},
        "purdue_dmz": {"pkts": 0, "rate": 0.0},
        "purdue_l2": {"pkts": 0, "rate": 0.0},
        "purdue_l1": {"pkts": 0, "rate": 0.0},
    }
    for r in rules:
        pair = f"{r['src']} {r['dst']}"
        if "10.10.40." in pair:
            subnet_traffic["purdue_it"]["pkts"] += r["pkts"]
            subnet_traffic["purdue_it"]["rate"] += r["pkt_rate"]
        if "10.10.30." in pair:
            subnet_traffic["purdue_dmz"]["pkts"] += r["pkts"]
            subnet_traffic["purdue_dmz"]["rate"] += r["pkt_rate"]
        if "10.10.20." in pair:
            subnet_traffic["purdue_l2"]["pkts"] += r["pkts"]
            subnet_traffic["purdue_l2"]["rate"] += r["pkt_rate"]
        if "10.10.10." in pair:
            subnet_traffic["purdue_l1"]["pkts"] += r["pkts"]
            subnet_traffic["purdue_l1"]["rate"] += r["pkt_rate"]

    ct_raw = run_cmd(["docker", "exec", "fw-industrial", "cat", "/proc/net/nf_conntrack"])
    conntrack = []
    for line in ct_raw.splitlines():
        if "10.10." not in line:
            continue
        m_prot = re.search(r"\b(tcp|udp|icmp)\b", line)
        srcs = re.findall(r"src=([0-9.]+)", line)
        dsts = re.findall(r"dst=([0-9.]+)", line)
        sports = re.findall(r"sport=(\d+)", line)
        dports = re.findall(r"dport=(\d+)", line)
        pkts_m = re.findall(r"packets=(\d+)", line)
        st_m = re.search(r"\b(ESTABLISHED|SYN_SENT|TIME_WAIT|ASSURED)\b", line)
        if srcs and dsts:
            conntrack.append({
                "prot": m_prot.group(1).upper() if m_prot else "IP",
                "src": srcs[0],
                "dst": dsts[0],
                "sport": sports[0] if sports else "-",
                "dport": dports[0] if dports else "-",
                "state": st_m.group(1) if st_m else "ACTIVE",
                "packets": pkts_m[0] if pkts_m else "0",
            })

    dmesg_raw = run_cmd(["docker", "exec", "fw-industrial", "dmesg"])
    drop_logs = [ln[-140:] for ln in dmesg_raw.splitlines() if "FW_DROP:" in ln][-8:]

    return {
        "ip_forward": ip_fwd,
        "fw_rules": rules,
        "total_fw_pkts": total_pkts,
        "total_drops": total_drops,
        "subnet_traffic": subnet_traffic,
        "conntrack": conntrack[:15],
        "drop_logs": drop_logs,
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/inventory":
            fw = get_fw_telemetry()
            payload = {
                "timestamp": time.strftime("%H:%M:%S"),
                "containers": get_containers(),
                **fw,
            }
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        else:
            raw = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8090), Handler).serve_forever()
