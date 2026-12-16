#!/usr/bin/env python3
import json
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pymodbus.client import ModbusTcpClient

PLC_HOST = "10.10.10.10"
PLC_PORT = 502
UNIT_ID = 1

HTML = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>HMI Gráfica — Nivel 2 Purdue</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #0b1120; color: #f1f5f9; margin: 0; padding: 24px; }
    .header { display: flex; justify-content: space-between; align-items: center; background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 16px 20px; margin-bottom: 20px; }
    .pill { background: #0369a1; padding: 6px 12px; border-radius: 999px; font-family: monospace; font-size: 13px; }
    h3 { color: #94a3b8; font-size: 13px; text-transform: uppercase; letter-spacing: .06em; margin: 18px 0 10px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 16px; }
    .lbl { font-size: 13px; color: #cbd5e1; }
    .val { font-size: 28px; font-weight: 700; font-family: monospace; color: #38bdf8; margin-top: 8px; }
    .on { color: #4ade80; }
    .off { color: #f87171; }
    .row { display: flex; gap: 8px; margin-top: 12px; align-items: center; }
    button { border: 0; border-radius: 6px; padding: 7px 12px; font-weight: 600; cursor: pointer; }
    .b-on { background: #22c55e; color: #052e16; }
    .b-off { background: #ef4444; color: #fff; }
    .b-set { background: #38bdf8; color: #082f49; }
    input { width: 90px; padding: 6px 8px; border-radius: 6px; border: 1px solid #475569; background: #0b1120; color: #f8fafc; font-family: monospace; }
  </style>
</head>
<body>
  <div class="header">
    <div>
      <div style="font-size:20px;font-weight:700;">HMI SUPERVISIÓN LÍNEA 1</div>
      <div style="font-size:13px;color:#94a3b8;margin-top:4px;">Nivel 2 (10.10.20.10) → PLC (10.10.10.10:502)</div>
    </div>
    <div class="pill" id="conn">CONECTANDO...</div>
  </div>

  <h3>Sensores y variables de proceso (HR0..HR4)</h3>
  <div class="grid" id="hr-cards"></div>

  <h3>Actuadores, sensores y alarmas (CO0..CO3)</h3>
  <div class="grid" id="co-cards"></div>

  <h3>Simulación manual de temperatura (HR0)</h3>
  <div class="card" style="max-width:340px;">
    <div class="lbl">Fijar valor en HR0 (°C):</div>
    <div class="row">
      <input id="hr0-input" type="number" value="25">
      <button class="b-set" onclick="setHR0()">Aplicar</button>
    </div>
  </div>

<script>
const HR_META = [
  "Temp. Tanque HR0 (°C)",
  "Presión Línea HR1 (bar)",
  "Caudal HR2 (L/min)",
  "Motor HR3 (RPM)",
  "Piezas HR4 (uds)"
];
const CO_META = [
  "Motor Principal (CO0)",
  "Bomba Refrigeración (CO1)",
  "Sensor Inductivo (CO2)",
  "Alarma Temperatura (CO3)"
];

async function setCoil(addr, state) {
  await fetch("/api/coil", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ address: addr, value: Boolean(state) })
  });
  poll();
}

async function setHR0() {
  const v = parseInt(document.getElementById("hr0-input").value, 10);
  if (Number.isNaN(v)) return;
  await fetch("/api/hr0", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ value: v })
  });
  poll();
}

async function poll() {
  try {
    const r = await fetch("/api/state");
    const d = await r.json();
    document.getElementById("conn").textContent = d.connected ? "PLC ONLINE · 10.10.10.10:502" : "SIN ENLACE PLC";

    document.getElementById("hr-cards").innerHTML = HR_META.map((label, i) => `
      <div class="card">
        <div class="lbl">${label}</div>
        <div class="val">${d.hr && d.hr[i] !== undefined ? d.hr[i] : "--"}</div>
      </div>
    `).join("");

    document.getElementById("co-cards").innerHTML = CO_META.map((label, i) => {
      const active = Boolean(d.co && d.co[i]);
      return `
        <div class="card">
          <div class="lbl">${label}</div>
          <div class="val ${active ? "on" : "off"}">${active ? "ACTIVO (1)" : "INACTIVO (0)"}</div>
          <div class="row">
            <button class="b-on" onclick="setCoil(${i}, true)">ON</button>
            <button class="b-off" onclick="setCoil(${i}, false)">OFF</button>
          </div>
        </div>
      `;
    }).join("");
  } catch (e) {
    document.getElementById("conn").textContent = "ERROR DE LECTURA";
  }
}

poll();
setInterval(poll, 1000);
</script>
</body>
</html>
"""


def read_plc():
    c = ModbusTcpClient(PLC_HOST, port=PLC_PORT, timeout=2)
    ok = False
    hr, co = [], []
    try:
        ok = c.connect()
        if ok:
            r1 = c.read_holding_registers(address=0, count=5, device_id=UNIT_ID)
            r2 = c.read_coils(address=0, count=4, device_id=UNIT_ID)
            if r1 is not None and not getattr(r1, "isError", lambda: True)():
                hr = list(getattr(r1, "registers", []) or [])
            if r2 is not None and not getattr(r2, "isError", lambda: True)():
                co = list((getattr(r2, "bits", []) or [])[:4])
    except Exception:
        traceback.print_exc()
    finally:
        try:
            c.close()
        except Exception:
            pass
    return {"connected": bool(ok), "hr": hr, "co": co}


class Handler(BaseHTTPRequestHandler):
    def _json(self, code, data):
        raw = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == "/api/state":
            self._json(200, read_plc())
        else:
            raw = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    def do_POST(self):
        ln = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(ln) or b"{}")
        c = ModbusTcpClient(PLC_HOST, port=PLC_PORT, timeout=2)
        ok = False
        try:
            ok = c.connect()
            if ok:
                if self.path == "/api/coil":
                    c.write_coil(address=int(body.get("address", 0)), value=bool(body.get("value", False)), device_id=UNIT_ID)
                elif self.path == "/api/hr0":
                    c.write_register(address=0, value=int(body.get("value", 0)), device_id=UNIT_ID)
        except Exception:
            traceback.print_exc()
        finally:
            try:
                c.close()
            except Exception:
                pass
        self._json(200, {"ok": bool(ok)})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
