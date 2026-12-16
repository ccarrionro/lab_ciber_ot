import json
import os
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FW_CONTAINER = os.getenv("FW_CONTAINER", "gw-purdue-fw")
PORT = int(os.getenv("UI_PORT", "8080"))

IFACE_MAP = {
    "eth0": {"cisco_if": "Gi1/0/1", "zone": "PURDUE-N4-IT", "subnet": "10.10.40.254/24"},
    "eth1": {"cisco_if": "Gi1/0/2", "zone": "PURDUE-N1-L1", "subnet": "10.10.10.254/24"},
    "eth2": {"cisco_if": "Gi1/0/3", "zone": "PURDUE-N2-L2", "subnet": "10.10.20.254/24"},
    "eth3": {"cisco_if": "Gi1/0/4", "zone": "PURDUE-N3-DMZ", "subnet": "10.10.30.254/24"},
}


def run_fw(cmd: str) -> str:
    p = subprocess.run(
        ["docker", "exec", FW_CONTAINER, "sh", "-c", cmd],
        capture_output=True,
        text=True,
        timeout=5,
    )
    return p.stdout.strip()


def get_telemetry() -> dict:
    ip_json_raw = run_fw("ip -j -s link show")
    ip_addr_raw = run_fw("ip -j addr show")
    ipt_raw = run_fw("iptables -L FORWARD -v -n --line-numbers")
    nat_raw = run_fw("iptables -t nat -L POSTROUTING -v -n --line-numbers")
    fwd_raw = run_fw("cat /proc/sys/net/ipv4/ip_forward")

    interfaces = []
    try:
        links = json.loads(ip_json_raw) if ip_json_raw else []
        addrs = {item.get("ifname"): item for item in (json.loads(ip_addr_raw) if ip_addr_raw else [])}
        for lk in links:
            name = lk.get("ifname", "")
            if name == "lo":
                continue
            meta = IFACE_MAP.get(name, {"cisco_if": name, "zone": "ZONE-OTHER", "subnet": "-"})
            rx = lk.get("stats64", {}).get("rx", lk.get("stats", {}).get("rx", {}))
            tx = lk.get("stats64", {}).get("tx", lk.get("stats", {}).get("tx", {}))
            ip_list = []
            for a in addrs.get(name, {}).get("addr_info", []):
                if a.get("family") == "inet":
                    ip_list.append(f"{a.get('local')}/{a.get('prefixlen')}")
            interfaces.append({
                "ifname": name,
                "cisco_if": meta["cisco_if"],
                "zone": meta["zone"],
                "ip": ", ".join(ip_list) or meta["subnet"],
                "operstate": lk.get("operstate", "UNKNOWN"),
                "rx_packets": rx.get("packets", 0),
                "rx_bytes": rx.get("bytes", 0),
                "rx_errors": rx.get("errors", 0),
                "tx_packets": tx.get("packets", 0),
                "tx_bytes": tx.get("bytes", 0),
                "tx_errors": tx.get("errors", 0),
            })
    except Exception as exc:
        interfaces = [{"ifname": "error", "cisco_if": "ERR", "zone": str(exc), "ip": "-", "operstate": "DOWN"}]

    return {
        "device": "CISCO-IE-FW-SIM (gw-purdue-fw)",
        "platform": "Industrial Security Appliance · Purdue Zone Gateway",
        "ip_forward": fwd_raw == "1",
        "interfaces": interfaces,
        "forward_acl": ipt_raw,
        "nat_postrouting": nat_raw,
    }


HTML_PAGE = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <title>Cisco Industrial FW Monitor · gw-purdue-fw</title>
  <style>
    body { font-family: Consolas, Monaco, monospace; background: #0f172a; color: #e2e8f0; margin: 0; padding: 20px; }
    .top { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; padding-bottom: 12px; margin-bottom: 18px; }
    .badge-ok { background: #14532d; color: #86efac; border: 1px solid #22c55e; padding: 4px 10px; border-radius: 4px; }
    .badge-warn { background: #451a03; color: #fcd34d; border: 1px solid #f59e0b; padding: 4px 10px; border-radius: 4px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin-bottom: 18px; }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 8px; padding: 14px; }
    .if-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
    .port-up { color: #4ade80; font-weight: bold; }
    .port-down { color: #f87171; font-weight: bold; }
    .zone { color: #38bdf8; font-size: 12px; margin-bottom: 6px; }
    .stats { font-size: 12px; color: #cbd5e1; line-height: 1.5; }
    pre { background: #020617; border: 1px solid #334155; border-radius: 8px; padding: 12px; overflow-x: auto; font-size: 12px; color: #a7f3d0; }
    h2 { font-size: 14px; color: #93c5fd; margin: 16px 0 8px; text-transform: uppercase; }
  </style>
</head>
<body>
  <div class="top">
    <div>
      <div style="font-size:18px;font-weight:bold;">CISCO INDUSTRIAL FIREWALL · gw-purdue-fw</div>
      <div style="font-size:12px;color:#94a3b8;">Segmentación de Zonas Purdue (N4 / N3 / N2 / N1-Z0) · Refresco cada 3s</div>
    </div>
    <div id="fwd-badge" class="badge-ok">IP_FORWARD: ...</div>
  </div>

  <h2>Estado de Interfaces Físicas / Virtuales (Cisco IOS Map)</h2>
  <div id="if-grid" class="grid"></div>

  <h2>Cadena FORWARD (ACL / Políticas de Zona)</h2>
  <pre id="acl-box">Cargando...</pre>

  <h2>Cadena POSTROUTING (NAT / MASQUERADE)</h2>
  <pre id="nat-box">Cargando...</pre>

  <script>
    async function refresh() {
      try {
        const res = await fetch('/api/telemetry');
        const d = await res.json();
        const badge = document.getElementById('fwd-badge');
        badge.textContent = d.ip_forward ? 'ROUTING / IP_FORWARD: ENABLED' : 'ROUTING / IP_FORWARD: DISABLED';
        badge.className = d.ip_forward ? 'badge-ok' : 'badge-warn';

        const grid = document.getElementById('if-grid');
        grid.innerHTML = (d.interfaces || []).map(i => {
          const up = (i.operstate || '').toUpperCase() === 'UP';
          return `
            <div class="card">
              <div class="if-head">
                <span><strong>${i.cisco_if}</strong> (${i.ifname})</span>
                <span class="${up ? 'port-up' : 'port-down'}">${up ? 'line protocol is up' : 'down'}</span>
              </div>
              <div class="zone">Zone: ${i.zone} · IP: ${i.ip}</div>
              <div class="stats">
                RX: ${i.rx_packets} pkts (${i.rx_bytes} B) · Err: ${i.rx_errors}<br/>
                TX: ${i.tx_packets} pkts (${i.tx_bytes} B) · Err: ${i.tx_errors}
              </div>
            </div>
          `;
        }).join('');

        document.getElementById('acl-box').textContent = d.forward_acl || '(vacío)';
        document.getElementById('nat-box').textContent = d.nat_postrouting || '(vacío)';
      } catch (e) {
        document.getElementById('acl-box').textContent = 'Error leyendo telemetría: ' + e;
      }
    }
    refresh();
    setInterval(refresh, 3000);
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/telemetry":
            payload = json.dumps(get_telemetry()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        else:
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
