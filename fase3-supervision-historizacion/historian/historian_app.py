import csv
import io
import json
import os
import sqlite3
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pymodbus.client import ModbusTcpClient

PLC_HOST = os.getenv("PLC_HOST", "10.10.10.11")
PLC_PORT = int(os.getenv("PLC_PORT", "502"))
UNIT_ID = int(os.getenv("UNIT_ID", "1"))
POLL_SEC = int(os.getenv("POLL_SEC", "5"))
DB_PATH = os.getenv("DB_PATH", "/data/historian.sqlite")
PORT = int(os.getenv("HIST_PORT", "8082"))


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS samples (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts_utc TEXT NOT NULL,
            ft101 INTEGER,
            pt102_x10 INTEGER,
            lt103_pct INTEGER,
            m101_vel_pct INTEGER,
            sp_lt103_pct INTEGER,
            m101_run INTEGER,
            xv104_open INTEGER,
            al105_hi INTEGER,
            estop INTEGER
        )
        """
    )
    conn.commit()
    conn.close()


def poll_loop():
    while True:
        client = ModbusTcpClient(PLC_HOST, port=PLC_PORT, timeout=2)
        if client.connect():
            try:
                hr = client.read_holding_registers(0, count=6, slave=UNIT_ID)
                co = client.read_coils(0, count=4, slave=UNIT_ID)
                if not hr.isError() and not co.isError():
                    regs = hr.registers
                    bits = [1 if b else 0 for b in co.bits[:4]]
                    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
                    conn = sqlite3.connect(DB_PATH)
                    conn.execute(
                        """
                        INSERT INTO samples (
                            ts_utc, ft101, pt102_x10, lt103_pct, m101_vel_pct, sp_lt103_pct,
                            m101_run, xv104_open, al105_hi, estop
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (ts, regs[0], regs[1], regs[2], regs[3], regs[4], bits[0], bits[1], bits[2], bits[3]),
                    )
                    conn.commit()
                    conn.close()
            finally:
                client.close()
        time.sleep(POLL_SEC)


def recent_rows(limit: int = 50) -> list[dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM samples ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def export_csv() -> str:
    rows = recent_rows(500)
    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(reversed(rows))
    return buf.getvalue()


HTML_PAGE = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <title>N3 Historian · Registro de Proceso</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 24px; }
    table { width: 100%; border-collapse: collapse; margin-top: 14px; font-size: 13px; }
    th, td { border: 1px solid #334155; padding: 6px 8px; text-align: left; }
    th { background: #1e293b; color: #93c5fd; }
    a { color: #38bdf8; }
  </style>
</head>
<body>
  <h1>Purdue Nivel 3 · Historizador de Proceso (n3-historian-sim)</h1>
  <p>Últimas muestras guardadas en SQLite · <a href="/export.csv">Descargar CSV</a> · <a href="/api/history">JSON</a></p>
  <table>
    <thead>
      <tr>
        <th>UTC</th><th>FT101</th><th>PT102(x10)</th><th>LT103(%)</th><th>Vel(%)</th><th>SP(%)</th><th>M101</th><th>XV104</th><th>AL105</th><th>ESTOP</th>
      </tr>
    </thead>
    <tbody id="tb"></tbody>
  </table>
  <script>
    async function loadHist() {
      const r = await fetch('/api/history?limit=25');
      const rows = await r.json();
      document.getElementById('tb').innerHTML = rows.map(x => `
        <tr>
          <td>${x.ts_utc}</td><td>${x.ft101}</td><td>${x.pt102_x10}</td><td>${x.lt103_pct}</td>
          <td>${x.m101_vel_pct}</td><td>${x.sp_lt103_pct}</td><td>${x.m101_run}</td>
          <td>${x.xv104_open}</td><td>${x.al105_hi}</td><td>${x.estop}</td>
        </tr>
      `).join('');
    }
    loadHist();
    setInterval(loadHist, 5000);
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/api/history"):
            raw = json.dumps(recent_rows(50)).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif self.path.startswith("/export.csv"):
            raw = export_csv().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="historian_samples.csv"')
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

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    init_db()
    threading.Thread(target=poll_loop, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
