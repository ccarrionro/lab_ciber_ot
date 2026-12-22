#!/usr/bin/env python3
import json
import os
import socket
import struct
import threading
import time
import urllib.request
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PLC_IP, MY_IP, DOCS_DIR = "10.20.10.10", "10.20.10.99", "/opt/docs"
LOCK = threading.Lock()
PACKET_LOG, TELEMETRY = deque(maxlen=90), deque(maxlen=40)
AUTO_PILOT, DEFENSE_ACTIVE, PLC_BLOCKED, PKT_SEQ = False, False, 0, 0
STATS = {"normal": 0, "threats": 0, "blocked": 0}


def to_hex(raw: bytes) -> str:
    if not raw:
        return "(sin payload — sonda TCP SYN / control interno)"
    out = []
    for i in range(0, len(raw), 16):
        c = raw[i:i + 16]
        h = " ".join(f"{b:02X}" for b in c)
        a = "".join(chr(b) if 32 <= b <= 126 else "." for b in c)
        out.append(f"{i:04X}: {h:<47}  |{a}|")
    return "\n".join(out)


def log_pkt(src, dst, port, proto, fc, cat, mitre, summary, raw=b""):
    global PKT_SEQ
    with LOCK:
        PKT_SEQ += 1
        if cat == "NORMAL":
            STATS["normal"] += 1
        elif cat == "BLOQUEADO":
            STATS["blocked"] += 1
        elif cat != "MITIGACION":
            STATS["threats"] += 1
        PACKET_LOG.appendleft({
            "id": PKT_SEQ,
            "ts": time.strftime("%H:%M:%S"),
            "src": src,
            "dst": dst,
            "port": port,
            "proto": proto,
            "fc": fc,
            "category": cat,
            "mitre": mitre,
            "summary": summary,
            "hex": to_hex(raw),
        })


def plc_api(path, payload=None):
    url = f"http://{PLC_IP}:9090{path}"
    if payload is None:
        req = urllib.request.Request(url, method="GET")
    else:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
    with urllib.request.urlopen(req, timeout=2.0) as r:
        return json.loads(r.read().decode("utf-8"))


def run_action(act):
    global DEFENSE_ACTIVE
    try:
        DEFENSE_ACTIVE = bool(plc_api("/status").get("defense_active", False))
        if act == "recon":
            abiertos = []
            for p in [21, 22, 80, 102, 443, 502, 1880, 4840, 20000, 44818]:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(0.2)
                if s.connect_ex((PLC_IP, p)) == 0:
                    abiertos.append(p)
                s.close()
                time.sleep(0.02)
            if DEFENSE_ACTIVE:
                log_pkt(MY_IP, PLC_IP, 0, "TCP-SYN", "SCAN", "BLOQUEADO", "T0846", f"DEFENSA ACTIVA: Sondeo desde {MY_IP} bloqueado por Whitelist")
                return {"ok": True, "detail": "Reconocimiento bloqueado por Lista Blanca OT"}
            log_pkt(MY_IP, PLC_IP, 0, "TCP-SYN", "SCAN", "RECON", "T0846", f"Puertos industriales expuestos: {abiertos}")
            return {"ok": True, "detail": f"Puertos abiertos descubiertos: {abiertos}"}

        elif act == "tamper":
            f = struct.pack(">HHHBBHH", 101, 0, 6, 1, 0x06, 1, 185)
            with socket.create_connection((PLC_IP, 502), timeout=2.0) as s:
                s.sendall(f)
                resp = s.recv(256)
            if len(resp) >= 8 and (resp[7] & 0x80):
                log_pkt(PLC_IP, MY_IP, 502, "Modbus/TCP", "EXC 0x86", "BLOQUEADO", "T0855", "DEFENSA ACTIVA DPI L7: Escritura 185C rechazada (0x86)", resp)
                return {"ok": True, "detail": "Inyección FC 06 BLOQUEADA por DPI L7 (Excepción 0x86)"}
            log_pkt(MY_IP, PLC_IP, 502, "Modbus/TCP", "FC 06", "CRITICO", "T0855", "Write Single Register -> Reg[1]=185C aceptado sin auth", f)
            return {"ok": True, "detail": "Inyección Modbus FC 06 (185 C) aceptada por el PLC"}

        elif act == "fc08":
            f = struct.pack(">HHHBBHH", 102, 0, 6, 1, 0x08, 0, 0)
            with socket.create_connection((PLC_IP, 502), timeout=2.0) as s:
                s.sendall(f)
                resp = s.recv(256)
            if len(resp) >= 8 and (resp[7] & 0x80):
                log_pkt(PLC_IP, MY_IP, 502, "Modbus/TCP", "EXC 0x88", "BLOQUEADO", "T0816", "DEFENSA ACTIVA DPI L7: Diagnóstico FC 08 rechazado (0x88)", resp)
                return {"ok": True, "detail": "Comando FC 08 BLOQUEADO por DPI L7"}
            log_pkt(MY_IP, PLC_IP, 502, "Modbus/TCP", "FC 08", "ALTA", "T0816", "Comando diagnóstico Modbus FC 08 ejecutado", f)
            return {"ok": True, "detail": "Comando diagnóstico Modbus FC 08 aceptado"}

        elif act == "s7opcua":
            cr = bytes([0x11, 0xE0, 0, 0, 0, 1, 0, 0xC1, 2, 1, 0, 0xC2, 2, 1, 2, 0xC0, 1, 0x0A])
            pkt_s7 = b"\x03\x00" + struct.pack(">H", 4 + len(cr)) + cr
            with socket.create_connection((PLC_IP, 102), timeout=2.0) as s:
                s.sendall(pkt_s7)
                r_s7 = s.recv(256)
            if len(r_s7) >= 6 and r_s7[5] == 0x80:
                log_pkt(PLC_IP, MY_IP, 102, "S7comm/COTP", "DR 0x80", "BLOQUEADO", "T0888", "DEFENSA ACTIVA: Sesión S7 sin credenciales rechazada", r_s7)
            else:
                log_pkt(MY_IP, PLC_IP, 102, "S7comm/COTP", "CC 0xD0", "MEDIA", "T0888", "Sesión ISO-on-TCP abierta sin protección de CPU", r_s7)

            hel = b"HELF" + struct.pack("<I", 32) + struct.pack("<IIIII", 0, 65536, 65536, 16777216, 0) + b"\x00\x00\x00\x00"
            with socket.create_connection((PLC_IP, 4840), timeout=2.0) as s:
                s.sendall(hel)
                r_opc = s.recv(256)
            if r_opc.startswith(b"ERRF"):
                log_pkt(PLC_IP, MY_IP, 4840, "OPC UA", "ERRF", "BLOQUEADO", "T0801", "DEFENSA ACTIVA: Endpoint anónimo rechazado (ERRF)", r_opc)
                return {"ok": True, "detail": "Sesiones anónimas S7comm y OPC UA BLOQUEADAS"}
            log_pkt(MY_IP, PLC_IP, 4840, "OPC UA", "ACKF", "MEDIA", "T0801", "Handshake OPC UA anónimo aceptado sin certificado X.509", r_opc)
            return {"ok": True, "detail": "Sesiones S7comm (102) y OPC UA (4840) enumeradas"}

        elif act == "restore":
            plc_api("/reset", {})
            log_pkt(MY_IP, PLC_IP, 9090, "Control OT", "RESET", "MITIGACION", "RECOVERY", "Proceso restaurado a valores seguros (75 C / 2.4 bar)")
            return {"ok": True, "detail": "Reactor restaurado a parámetros seguros (75 C)"}
    except Exception as e:
        return {"ok": False, "detail": str(e)}


def make_report():
    st = plc_api("/status")
    regs = st.get("registers", [52, 75, 24, 0])
    with LOCK:
        pkts, sc, d_act = list(PACKET_LOG), dict(STATS), bool(st.get("defense_active", False))
    inc = [p for p in pkts if p["category"] in ("RECON", "CRITICO", "ALTA", "MEDIA", "BLOQUEADO")]
    fn = f"informe_auditoria_zona0_{time.strftime('%Y%m%d_%H%M%S')}.md"
    rows = "\n".join(
        f"| {p['ts']} | `{p['src']}` -> `{p['dst']}:{p['port']}` | {p['proto']} (`{p['fc']}`) | **{p['category']}** | `{p['mitre']}` | {p['summary']} |"
        for p in reversed(inc[:25])
    ) or "| - | - | - | SIN INCIDENTES | - | Solo tráfico normal FC 03 |"
    hexs = "\n\n".join(
        f"#### Evidencia #{p['id']} — {p['proto']} ({p['fc']}) [{p['category']}]\n```text\n{p['hex']}\n```"
        for p in reversed(inc[:5])
    ) or "_Sin tramas anómalas._"
    md = f'''# Informe Técnico de Auditoría y Defensa Activa — Zona 0/1 (Purdue)

- **Fecha:** {time.strftime('%Y-%m-%d %H:%M:%S')} | **Subred:** `10.20.10.0/24` (Nivel 0/1)
- **Normativa:** ISA/IEC 62443-3-2 / 3-3 y MITRE ATT&CK for ICS
- **Defensa Activa IPS L7:** **{"ACTIVA" if d_act else "DESACTIVADA"}**

## 1. Métricas de Sesión y Estado del Reactor (`10.20.10.10`)
| Indicador | Valor | Estado |
| :--- | :---: | :--- |
| Tramas normales (`FC 03`) | {sc['normal']} | Sondeo determinista `.15` y `.20` |
| Amenazas sin bloqueo | {sc['threats']} | Impacto directo con Defensa OFF |
| Ataques bloqueados por IPS | {max(sc['blocked'], st.get('blocked_count', 0))} | Rechazo `0x86` / `0x88` / `DR 0x80` / `ERRF` |
| Nivel / Temp / Presión | {regs[0]}% / {regs[1]}°C / {round(regs[2]/10.0,1)} bar | {"CRÍTICO" if regs[1]>=120 else "Nominal"} |

## 2. Cronología de Eventos Detectados
| Hora | Flujo | Protocolo | Estado | MITRE | Detalle |
| :--- | :--- | :--- | :--- | :---: | :--- |
{rows}

## 3. Volcados Hexadecimales Capturados
{hexs}
'''
    os.makedirs(DOCS_DIR, exist_ok=True)
    with open(os.path.join(DOCS_DIR, fn), "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    return {"ok": True, "filename": fn, "path": f"docs/{fn}", "markdown": md}



TRAIN_FILE = "/opt/formacion/progreso_formacion_ot.json"

def load_training():
    if not os.path.exists(TRAIN_FILE):
        return {"sesiones": [], "done": 0, "total": 0, "pct": 0.0}
    with open(TRAIN_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    ses = data.get("sesiones", [])
    done = sum(1 for s in ses if s.get("completada"))
    total = len(ses)
    pct = round((done / total) * 100, 1) if total else 0.0
    return {"sesiones": ses, "done": done, "total": total, "pct": pct}


def toggle_training(sid: int):
    if not os.path.exists(TRAIN_FILE):
        return {"ok": False}
    with open(TRAIN_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    for s in data.get("sesiones", []):
        if s.get("id") == sid:
            s["completada"] = not s.get("completada", False)
            break
    with open(TRAIN_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return {"ok": True, **load_training()}

def bg_loops():
    global DEFENSE_ACTIVE, PLC_BLOCKED
    seq, idx = ["recon", "tamper", "restore", "fc08", "s7opcua"], 0
    while True:
        try:
            st = plc_api("/status")
            DEFENSE_ACTIVE = bool(st.get("defense_active", False))
            PLC_BLOCKED = int(st.get("blocked_count", 0))
            r = st.get("registers", [52, 75, 24, 0])
            with LOCK:
                TELEMETRY.append({"ts": time.strftime("%H:%M:%S"), "nivel": r[0], "temp": r[1], "presion": round(r[2] / 10.0, 1)})
                auto = AUTO_PILOT
            resp = struct.pack(">HHHBBHHHH", int(time.time()) % 60000, 0, 11, 1, 0x03, 8, r[0], r[1], r[2], r[3])
            log_pkt("10.20.10.15", PLC_IP, 502, "Modbus/TCP", "FC 03", "NORMAL", "-", f"Nivel:{r[0]}% | Temp:{r[1]}C | Pres:{r[2]/10.0}bar", resp)
            if auto and int(time.time()) % 8 < 2:
                run_action(seq[idx % len(seq)])
                idx += 1
        except Exception:
            pass
        time.sleep(2.0)


HTML = '''<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><title>OT Studio Zona 0/1</title>
<style>
body{margin:0;font-family:system-ui,sans-serif;background:#0b1120;color:#e5e7eb}
header{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;padding:12px 20px;background:#111827;border-bottom:1px solid #1f2937;gap:8px}
header h1{margin:0;font-size:1.08rem;color:#38bdf8}
.links a,.links button{color:#e5e7eb;text-decoration:none;background:#1e293b;border:1px solid #334155;padding:6px 11px;border-radius:6px;font-size:.82rem;margin-left:5px;cursor:pointer}
.grid{display:grid;grid-template-columns:350px 1fr;gap:14px;padding:14px 20px}@media(max-width:950px){.grid{grid-template-columns:1fr}}
.card{background:#111827;border:1px solid #1f2937;border-radius:10px;padding:14px;margin-bottom:12px}
.card h2{margin:0 0 10px;font-size:.88rem;text-transform:uppercase;color:#9ca3af}
.box{padding:10px;border-radius:8px;border:1px solid #334155;background:#0f172a;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center}
.box.on{border-color:#10b981;background:rgba(16,185,129,.14)}
.btn{width:100%;text-align:left;padding:9px 12px;margin-bottom:7px;border-radius:7px;border:1px solid #1f2937;background:#162033;color:#e5e7eb;cursor:pointer;font-size:.86rem}
.btn:hover{border-color:#38bdf8}.btn small{display:block;color:#9ca3af;font-size:.75rem}
.b-red{border-left:4px solid #ef4444}.b-yel{border-left:4px solid #f59e0b}.b-blu{border-left:4px solid #38bdf8}.b-grn{border-left:4px solid #22c55e}.b-pur{border-left:4px solid #a855f7}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:12px}
.m{background:#0f172a;border:1px solid #1f2937;border-radius:8px;padding:10px}.m small{color:#9ca3af;font-size:.75rem}.m div{font-size:1.3rem;font-weight:700;margin-top:3px}
.banner{padding:9px 12px;border-radius:7px;margin-bottom:12px;font-weight:600;font-size:.88rem;background:rgba(34,197,94,.12);border:1px solid rgba(34,197,94,.4);color:#86efac}
.banner.crit{background:rgba(239,68,68,.16);border-color:#ef4444;color:#fca5a5}
.twrap{max-height:240px;overflow-y:auto;border:1px solid #1f2937;border-radius:8px}
table{width:100%;border-collapse:collapse;font-size:.8rem}th,td{padding:7px 9px;text-align:left;border-bottom:1px solid #1f2937}
th{background:#0f172a;position:sticky;top:0;color:#9ca3af}tr:hover{background:#1e293b;cursor:pointer}
.tag{padding:2px 6px;border-radius:4px;font-size:.72rem;font-weight:700}
.t-NORMAL{background:rgba(34,197,94,.18);color:#86efac}.t-RECON,.t-MEDIA{background:rgba(56,189,248,.18);color:#7dd3fc}
.t-ALTA{background:rgba(245,158,11,.2);color:#fcd34d}.t-CRITICO{background:rgba(239,68,68,.24);color:#fca5a5}
.t-BLOQUEADO{background:rgba(16,185,129,.25);color:#6ee7b7}.t-MITIGACION{background:rgba(168,85,247,.2);color:#d8b4fe}
pre{background:#090d16;border:1px solid #1f2937;border-radius:8px;padding:10px;font-size:.78rem;color:#93c5fd;overflow-x:auto;margin:9px 0 0;min-height:70px}
#repBox{display:none;margin-top:12px;background:#090d16;border:1px solid #334155;border-radius:8px;padding:12px}
textarea{width:100%;height:220px;background:#0b1120;color:#e2e8f0;border:1px solid #1f2937;border-radius:6px;padding:8px;font-family:monospace;font-size:.78rem;margin-top:8px}
</style></head><body>
<header><h1>ZONA 0/1 OT STUDIO — Amenazas, Defensa Activa e Informes</h1>
<div class="links"><button onclick="toggleTrain()">Plan de Formación</button><button onclick="genRep()">Generar Informe (.md)</button>
<a href="http://localhost:3000" target="_blank">Wireshark (:3000)</a>
<a href="https://localhost:5636" target="_blank">EveBox (:5636)</a>
<a href="http://localhost:1881" target="_blank">FUXA (:1881)</a></div></header>
<div id="trainCard" class="card" style="display:none;margin:0 20px 14px"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px"><h2 style="margin:0">Plan de Formación Continua OT/ICS (<span id="trPct">0%</span>)</h2><button onclick="toggleTrain()" style="background:#1e293b;color:#fff;border:1px solid #475569;padding:4px 10px;border-radius:5px;cursor:pointer">Ocultar</button></div><div style="background:#0f172a;height:8px;border-radius:4px;overflow:hidden;margin-bottom:10px"><div id="trBar" style="background:#10b981;height:100%;width:0%"></div></div><div class="twrap" style="max-height:260px"><table><thead><tr><th>OK</th><th>#</th><th>Fecha</th><th>Tipo</th><th>Objetivo / Prueba Práctica</th><th>Temario</th></tr></thead><tbody id="trBody"></tbody></table></div></div><div class="grid"><div>
<div class="card"><h2>1. Defensa Activa y Automatización</h2>
<div id="dBox" class="box"><div><strong id="dTitle">Defensa Activa: OFF</strong><div id="dSub" style="font-size:.75rem;color:#9ca3af">PLC expuesto sin filtrado L7</div></div>
<input type="checkbox" id="dChk" style="width:20px;height:20px" onchange="post('/api/defense',{enabled:this.checked})"></div>
<div class="box" style="margin:0"><div><strong>Piloto Automático (Demo)</strong><div style="font-size:.75rem;color:#9ca3af">Escenarios automáticos cada 8s</div></div>
<input type="checkbox" id="aChk" style="width:20px;height:20px" onchange="post('/api/autopilot',{enabled:this.checked})"></div></div>
<div class="card"><h2>2. Simulador de Incidentes OT</h2>
<button class="btn b-blu" onclick="atk('recon')">Reconocimiento Activo (T0846)<small>Barrido TCP SYN puertos industriales</small></button>
<button class="btn b-red" onclick="atk('tamper')">Inyección Térmica FC 06 (T0855)<small>Escribe 185 °C en Reg[1]</small></button>
<button class="btn b-yel" onclick="atk('fc08')">Perturbación Diagnóstica FC 08 (T0816)<small>Comando diagnóstico Modbus 0x0000</small></button>
<button class="btn b-blu" onclick="atk('s7opcua')">Enumeración S7comm (102) + OPC UA (4840)<small>Sesiones COTP 0xE0 y HELF anónimas</small></button>
<button class="btn b-grn" onclick="atk('restore')">Restaurar Proceso Seguro (75 °C)<small>Restablece consignas nominales</small></button>
<button class="btn b-pur" onclick="genRep()">Generar Informe Técnico de Auditoría<small>Exporta evidencias a docs/*.md</small></button>
<div id="toast" style="font-size:.8rem;color:#38bdf8;margin-top:6px">Listo.</div></div></div>
<div><div class="card"><h2>Estado del Reactor (10.20.10.10)</h2>
<div id="ban" class="banner">OPERACIÓN NORMAL — Parámetros físicos seguros</div>
<div class="metrics">
<div class="m"><small>Nivel Tanque</small><div id="mN">-- %</div></div>
<div class="m"><small>Temperatura</small><div id="mT">-- °C</div></div>
<div class="m"><small>Presión</small><div id="mP">-- bar</div></div>
<div class="m"><small>Normal / Amenaza / Bloq.</small><div id="mS">0 / 0 / 0</div></div></div>
<div style="background:#0f172a;border:1px solid #1f2937;border-radius:8px;padding:8px;margin-bottom:12px">
<div style="font-size:.74rem;color:#9ca3af">Temperatura (°C, rojo) vs Presión (×10 bar, azul)</div>
<svg id="svg" viewBox="0 0 600 80" width="100%" height="80"></svg></div>
<h2>Tráfico en Vivo (Clic en fila para ver Hexadecimal)</h2>
<div class="twrap"><table><thead><tr><th>Hora</th><th>Flujo</th><th>Protocolo</th><th>FC</th><th>Estado</th><th>Detalle</th></tr></thead><tbody id="tb"></tbody></table></div>
<pre id="hex">Haz clic en cualquier paquete para ver su volcado hexadecimal...</pre>
<div id="repBox"><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
<strong id="repLbl" style="color:#d8b4fe">Informe</strong>
<button onclick="dlRep()" style="background:#1e293b;color:#fff;border:1px solid #475569;padding:5px 10px;border-radius:5px;cursor:pointer">Descargar .md</button>
<button onclick="document.getElementById('repBox').style.display='none'" style="background:#1e293b;color:#fff;border:1px solid #475569;padding:5px 10px;border-radius:5px;cursor:pointer">Cerrar</button>
</div><textarea id="repTxt" readonly></textarea></div></div></div></div>
<script>
let repFn="informe_zona0.md";
async function post(u,b){const r=await fetch(u,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)});const d=await r.json();document.getElementById("toast").textContent=d.detail||"Actualizado";load();}
function atk(a){document.getElementById("toast").textContent="Ejecutando "+a+"...";post("/api/attack",{action:a});}
async function genRep(){const r=await fetch("/api/report",{method:"POST"});const d=await r.json();if(d.ok){repFn=d.filename;document.getElementById("repLbl").textContent="Guardado: "+d.path;document.getElementById("repTxt").value=d.markdown;document.getElementById("repBox").style.display="block";document.getElementById("toast").textContent="Informe guardado en "+d.path;}}
function dlRep(){const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([document.getElementById("repTxt").value],{type:"text/markdown"}));a.download=repFn;a.click();}
async function load(){try{const d=await(await fetch("/api/state")).json();
document.getElementById("aChk").checked=d.auto_pilot;document.getElementById("dChk").checked=d.defense_active;
document.getElementById("dBox").className=d.defense_active?"box on":"box";
document.getElementById("dTitle").textContent=d.defense_active?"Defensa Activa: PROTEGIENDO PLC":"Defensa Activa: OFF";
document.getElementById("dSub").textContent=d.defense_active?"Whitelist IP + DPI Modbus + Cierre S7/OPC UA":"PLC expuesto sin filtrado L7";
document.getElementById("mS").textContent=`${d.stats.normal} / ${d.stats.threats} / ${Math.max(d.stats.blocked,d.plc_blocked_count||0)}`;
if(d.telemetry.length){const l=d.telemetry[d.telemetry.length-1];
document.getElementById("mN").textContent=l.nivel+" %";document.getElementById("mT").textContent=l.temp+" °C";document.getElementById("mP").textContent=l.presion+" bar";
const b=document.getElementById("ban");b.className=l.temp>=120?"banner crit":"banner";
b.textContent=l.temp>=120?`ALERTA CRÍTICA — Sobretemperatura (${l.temp} °C) y presión (${l.presion} bar)`:(d.defense_active?"OPERACIÓN NORMAL Y PROTEGIDA (IPS Activo)":"OPERACIÓN NORMAL — Parámetros seguros");
if(d.telemetry.length>1){const pt=d.telemetry.map((p,i)=>`${(i/(d.telemetry.length-1))*600},${80-Math.min(74,Math.max(6,(p.temp/210)*80))}`).join(" ");
const pp=d.telemetry.map((p,i)=>`${(i/(d.telemetry.length-1))*600},${80-Math.min(74,Math.max(6,((p.presion*10)/110)*80))}`).join(" ");
document.getElementById("svg").innerHTML=`<polyline fill="none" stroke="#38bdf8" stroke-width="2" points="${pp}"/><polyline fill="none" stroke="#ef4444" stroke-width="2.2" points="${pt}"/>`;}}
document.getElementById("tb").innerHTML=d.packets.map(p=>`<tr onclick='document.getElementById("hex").textContent=${JSON.stringify(p.hex)}'><td>${p.ts}</td><td>${p.src}→${p.dst}:${p.port}</td><td>${p.proto}</td><td><b>${p.fc}</b></td><td><span class="tag t-${p.category}">${p.category}</span></td><td>${p.summary}</td></tr>`).join("");
}catch(e){}}
setInterval(load,1500);load();

async function toggleTrain(){const c=document.getElementById("trainCard");const show=c.style.display==="none";c.style.display=show?"block":"none";if(show)loadTrain();}
async function loadTrain(){const d=await(await fetch("/api/training")).json();document.getElementById("trPct").textContent=`${d.done}/${d.total} (${d.pct}%)`;document.getElementById("trBar").style.width=d.pct+"%";document.getElementById("trBody").innerHTML=d.sesiones.map(s=>`<tr style="opacity:${s.completada?.55:1}"><td><input type="checkbox" ${s.completada?"checked":""} onchange="flipTrain(${s.id})"></td><td><b>#${String(s.id).padStart(2,"0")}</b></td><td>${s.fecha} ${s.hora}</td><td><span class="tag t-NORMAL">${s.tipo}</span></td><td><b>${s.titulo}</b><div style="font-size:.73rem;color:#9ca3af;margin-top:2px">📌 ${s.accion}</div><div style="font-size:.73rem;color:#34d399;margin-top:2px">🧪 <b>Prueba:</b> ${s.practica||"-"}</div></td><td>${s.link?`<a href="${s.link}" target="_blank" style="color:#60a5fa;text-decoration:underline;font-size:.78rem">${s.link_label||"Abrir"}</a>`:"-"}</td></tr>`).join("");}
async function flipTrain(id){await fetch("/api/training/toggle",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({id})});loadTrain();}
</script></body></html>'''


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _j(self, o, c=200):
        b = json.dumps(o).encode("utf-8")
        self.send_response(c)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path == "/api/training":
            self._j(load_training())
        elif self.path == "/api/state":
            with LOCK:
                self._j({
                    "auto_pilot": AUTO_PILOT,
                    "defense_active": DEFENSE_ACTIVE,
                    "plc_blocked_count": PLC_BLOCKED,
                    "stats": dict(STATS),
                    "telemetry": list(TELEMETRY),
                    "packets": list(PACKET_LOG),
                })
        else:
            b = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

    def do_POST(self):
        global AUTO_PILOT, DEFENSE_ACTIVE
        l = int(self.headers.get("Content-Length", 0))
        d = json.loads(self.rfile.read(l).decode("utf-8")) if l else {}
        if self.path == "/api/attack":
            self._j(run_action(d.get("action", "")))
        elif self.path == "/api/defense":
            st = plc_api("/defense", {"enabled": bool(d.get("enabled", False))})
            DEFENSE_ACTIVE = bool(st.get("defense_active", False))
            log_pkt(MY_IP, PLC_IP, 9090, "Control IPS", "IPS-" + ("ON" if DEFENSE_ACTIVE else "OFF"), "MITIGACION", "IEC-62443", f"Defensa Activa {'ACTIVADA' if DEFENSE_ACTIVE else 'DESACTIVADA'}")
            self._j({"ok": True, "defense_active": DEFENSE_ACTIVE})
        elif self.path == "/api/autopilot":
            with LOCK:
                AUTO_PILOT = bool(d.get("enabled", False))
            self._j({"ok": True})
        elif self.path == "/api/training/toggle":
            self._j(toggle_training(int(d.get("id", 0))))
        elif self.path == "/api/report":
            self._j(make_report())
        else:
            self._j({"ok": False}, 404)


if __name__ == "__main__":
    threading.Thread(target=bg_loops, daemon=True).start()
    print("[OT-STUDIO] Consola activa en http://0.0.0.0:8080", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()
