docker exec -d hmi-operador-l2 sh -c 'cat << "EOF" > /tmp/hmi_web.py
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pymodbus.client import ModbusTcpClient

HTML = """<!doctype html><html><head><meta charset="utf-8"><title>HMI Linea 1</title>
<style>body{font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:20px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}
.card{background:#1e293b;border:1px solid #334155;border-radius:8px;padding:14px}
.val{font-size:28px;font-weight:bold;color:#38bdf8;margin-top:6px}</style></head>
<body><h2>HMI PLC-LINEA1-L1 (10.10.20.254:502)</h2><div class="grid" id="g"></div>
<script>
async function tick(){
const r = await fetch("/api/data"); const d = await r.json();
const labels = ["Temp PT100 (HR0)","Presion (HR1)","Caudal (HR2)","Motor RPM (HR3)","Piezas (HR4)"];
const clabels = ["Motor CO0","Bomba CO1","Inductivo CO2","Alarma CO3"];
let h = labels.map((l,i)=>`<div class="card"><div>${l}</div><div class="val">${d.hr[i] ?? "--"}</div></div>`).join("");
h += clabels.map((l,i)=>`<div class="card"><div>${l}</div><div class="val">${d.co[i] ? "ON (1)" : "OFF (0)"}</div></div>`).join("");
document.getElementById("g").innerHTML = h;
}
tick(); setInterval(tick, 1000);
</script></body></html>"""

class Handler(BaseHTTPRequestHandler):
def do_GET(self):
    if self.path == "/api/data":
        c = ModbusTcpClient("10.10.20.254", port=502, timeout=2)
        hr, co = [], []
        if c.connect():
            r1 = c.read_holding_registers(address=0, count=5, device_id=1)
            r2 = c.read_coils(address=0, count=4, device_id=1)
            hr = getattr(r1, "registers", []) or []
            co = (getattr(r2, "bits", []) or [])[:4]
            c.close()
        body = json.dumps({"hr": hr, "co": co}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    else:
        body = HTML.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
def log_message(self, *args): pass

ThreadingHTTPServer(("0.0.0.0", 8085), Handler).serve_forever()
EOF
python3 /tmp/hmi_web.py'