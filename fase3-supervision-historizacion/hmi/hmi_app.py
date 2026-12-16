import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pymodbus.client import ModbusTcpClient

PLC_HOST = os.getenv("PLC_HOST", "10.10.10.11")
PLC_PORT = int(os.getenv("PLC_PORT", "502"))
UNIT_ID = int(os.getenv("UNIT_ID", "1"))
PORT = int(os.getenv("HMI_PORT", "8081"))


def read_plc() -> dict:
    client = ModbusTcpClient(PLC_HOST, port=PLC_PORT, timeout=2)
    if not client.connect():
        return {"online": False, "error": f"Sin conexión a {PLC_HOST}:{PLC_PORT}"}
    try:
        hr = client.read_holding_registers(0, count=6, slave=UNIT_ID)
        co = client.read_coils(0, count=4, slave=UNIT_ID)
        if hr.isError() or co.isError():
            return {"online": False, "error": "Error en respuesta Modbus"}
        regs = hr.registers
        bits = [bool(b) for b in co.bits[:4]]
        return {
            "online": True,
            "plc": f"{PLC_HOST}:{PLC_PORT}",
            "hr": {
                "HR0_caudal_FT101": regs[0],
                "HR1_presion_bar": round(regs[1] / 10.0, 1),
                "HR2_nivel_LT103_pct": regs[2],
                "HR3_vel_M101_pct": regs[3],
                "HR4_consigna_pct": regs[4],
                "HR5_reservado": regs[5],
            },
            "co": {
                "CO0_M101_marcha": bits[0],
                "CO1_XV104_abierta": bits[1],
                "CO2_AL105_alarma": bits[2],
                "CO3_ESTOP": bits[3],
            },
        }
    finally:
        client.close()


def write_plc(payload: dict) -> dict:
    client = ModbusTcpClient(PLC_HOST, port=PLC_PORT, timeout=2)
    if not client.connect():
        return {"ok": False, "error": f"Sin conexión a {PLC_HOST}:{PLC_PORT}"}
    try:
        if "consigna" in payload:
            sp = max(10, min(90, int(payload["consigna"])))
            client.write_register(4, sp, slave=UNIT_ID)
        if "m101" in payload:
            client.write_coil(0, bool(payload["m101"]), slave=UNIT_ID)
        if "estop" in payload:
            client.write_coil(3, bool(payload["estop"]), slave=UNIT_ID)
        return {"ok": True}
    finally:
        client.close()


HTML_PAGE = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <title>N2 HMI · Supervisión de Proceso</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #0b1120; color: #f1f5f9; margin: 0; padding: 24px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin: 16px 0; }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 16px; }
    .val { font-size: 26px; font-weight: 700; color: #38bdf8; margin-top: 6px; }
    .alarm { color: #f87171; font-weight: 700; }
    .ok { color: #4ade80; font-weight: 700; }
    button, input { padding: 8px 12px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #f8fafc; margin-right: 8px; }
    button { cursor: pointer; background: #0284c7; border-color: #0284c7; }
    button.warn { background: #dc2626; border-color: #dc2626; }
  </style>
</head>
<body>
  <h1>Purdue Nivel 2 · HMI Local (n2-hmi-sim)</h1>
  <div id="status">Conectando...</div>
  <div class="grid" id="metrics"></div>
  <div class="card">
    <h3>Control de Operador</h3>
    <label>Consigna LT103 (%): <input id="sp" type="number" min="10" max="90" value="80" /></label>
    <button onclick="setConsigna()">Aplicar Consigna (HR4)</button>
    <br/><br/>
    <button onclick="setCoil('m101', true)">Marcha M101 (CO0=1)</button>
    <button onclick="setCoil('m101', false)">Paro M101 (CO0=0)</button>
    <button class="warn" onclick="setCoil('estop', true)">ESTOP ON (CO3=1)</button>
    <button onclick="setCoil('estop', false)">Rearmar ESTOP (CO3=0)</button>
  </div>
  <script>
    async function loadState() {
      const r = await fetch('/api/state');
      const d = await r.json();
      const st = document.getElementById('status');
      if (!d.online) {
        st.innerHTML = '<span class="alarm">PLC OFFLINE:</span> ' + (d.error || '');
        return;
      }
      st.innerHTML = '<span class="ok">PLC ONLINE</span> · ' + d.plc;
      const hr = d.hr, co = d.co;
      document.getElementById('metrics').innerHTML = `
        <div class="card"><div>Caudal FT101</div><div class="val">${hr.HR0_caudal_FT101}</div></div>
        <div class="card"><div>Presión PT102</div><div class="val">${hr.HR1_presion_bar} bar</div></div>
        <div class="card"><div>Nivel LT103</div><div class="val">${hr.HR2_nivel_LT103_pct}%</div></div>
        <div class="card"><div>Consigna / Vel M101</div><div class="val">${hr.HR4_consigna_pct}% / ${hr.HR3_vel_M101_pct}%</div></div>
        <div class="card"><div>Bomba M101 / Válvula XV104</div><div class="val" style="font-size:18px">${co.CO0_M101_marcha ? 'MARCHA' : 'PARO'} / ${co.CO1_XV104_abierta ? 'ABIERTA' : 'CERRADA'}</div></div>
        <div class="card"><div>Alarma AL105 / ESTOP</div><div class="val" style="font-size:18px">${co.CO2_AL105_alarma ? '<span class="alarm">ALARMA</span>' : '<span class="ok">NORMAL</span>'} / ${co.CO3_ESTOP ? '<span class="alarm">ESTOP</span>' : 'OFF'}</div></div>
      `;
    }
    async function sendCmd(body) {
      await fetch('/api/cmd', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body) });
      loadState();
    }
    function setConsigna() { sendCmd({ consigna: parseInt(document.getElementById('sp').value, 10) }); }
    function setCoil(k, v) { const o = {}; o[k] = v; sendCmd(o); }
    loadState();
    setInterval(loadState, 2000);
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/state":
            raw = json.dumps(read_plc()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        else:
            raw = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    def do_POST(self):
        if self.path == "/api/cmd":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length) or b"{}")
            res = json.dumps(write_plc(data)).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(res)))
            self.end_headers()
            self.wfile.write(res)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
