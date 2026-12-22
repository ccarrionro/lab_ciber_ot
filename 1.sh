cat << 'EOF' > /mnt/c/tmp/CS_OT/LAB/actualizar_inicio.sh
#!/usr/bin/env bash
set -euo pipefail

LAB="/mnt/c/tmp/CS_OT/LAB"
HTML="$LAB/inicio.html"
CACHE="$LAB/inventario_cache.json"

if [ ! -f "$HTML" ]; then
  echo "ERROR: No se encontró $HTML"
  exit 1
fi

python3 - "$LAB" "$HTML" "$CACHE" << 'PY'
import json
import re
import subprocess
import sys
from pathlib import Path

lab_dir = Path(sys.argv[1])
html_path = Path(sys.argv[2])
cache_path = Path(sys.argv[3])

# 1. Cargar caché previa (IPs y MACs vistas cuando los contenedores estaban encendidos)
cache = {}
if cache_path.exists():
    try:
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    except Exception:
        cache = {}

# 2. Extraer IPs estáticas definidas en los docker-compose.yml por si un contenedor nunca se guardó en caché
static_ips = {}
compose_files = [
    lab_dir / "fase1-infra-purdue/docker-compose.yml",
    lab_dir / "fase2-control-campo/docker-compose.yml",
    lab_dir / "fase3-supervision-historizacion/docker-compose.yml",
    lab_dir / "fase3-scada-hmi-oss/docker-compose.yml",
    lab_dir / "zona0-analisis/docker-compose.yml",
]

for cf in compose_files:
    if not cf.exists():
        continue
    current_name = None
    for line in cf.read_text(encoding="utf-8", errors="ignore").splitlines():
        m_name = re.search(r"container_name:\s*['\"]?([A-Za-z0-9_.-]+)['\"]?", line)
        if m_name:
            current_name = m_name.group(1)
        m_ip = re.search(r"ipv4_address:\s*['\"]?([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)['\"]?", line)
        if m_ip and current_name:
            static_ips.setdefault(current_name, [])
            if m_ip.group(1) not in static_ips[current_name]:
                static_ips[current_name].append(m_ip.group(1))

# 3. Inspeccionar TODOS los contenedores (activos y parados)
names = subprocess.check_output(
    ["docker", "ps", "-a", "--format", "{{.Names}}"],
    text=True
).splitlines()
names = sorted([n.strip() for n in names if n.strip()])

rows = []
for c in names:
    raw = subprocess.check_output(["docker", "inspect", c], text=True)
    info = json.loads(raw)[0]
    state = info.get("State", {}).get("Status", "desconocido")
    net_mode = info.get("HostConfig", {}).get("NetworkMode", "")
    networks = info.get("NetworkSettings", {}).get("Networks", {}) or {}

    live_entries = []
    if net_mode == "host":
        live_entries.append(("host", "127.0.0.1 (host)", "-"))
    else:
        for net_name, net_data in networks.items():
            ip = net_data.get("IPAddress") or ""
            mac = net_data.get("MacAddress") or ""
            if ip or mac:
                live_entries.append((net_name, ip or "-", mac or "-"))

    # Guardar en caché si tiene datos en vivo
    if live_entries:
        cache[c] = [{"net": n, "ip": i, "mac": m} for n, i, m in live_entries]
        entries = cache[c]
        source_tag = ""
    # Si está parado y existe en caché, usar la última IP/MAC conocida
    elif c in cache:
        entries = cache[c]
        source_tag = " <small style='color:#94a3b8;'>(última conocida)</small>"
    # Si no está en caché, usar IP estática de docker-compose si existe
    elif c in static_ips:
        entries = [{"net": "compose", "ip": ip, "mac": "-"} for ip in static_ips[c]]
        source_tag = " <small style='color:#94a3b8;'>(estática)</small>"
    else:
        net_names = ", ".join(networks.keys()) if networks else (net_mode or "-")
        entries = [{"net": net_names, "ip": "-", "mac": "-"}]
        source_tag = " <small style='color:#94a3b8;'>(sin encender)</small>"

    # Puertos expuestos (también desde HostConfig.PortBindings para que salgan aunque esté parado)
    pb = info.get("HostConfig", {}).get("PortBindings") or {}
    port_list = []
    for c_port, bindings in pb.items():
        if bindings:
            for b in bindings:
                hp = b.get("HostPort", "")
                if hp:
                    port_list.append(f"{hp}→{c_port}")
    ports_str = ", ".join(sorted(set(port_list))) if port_list else "-"

    net_col = "<br>".join(f"<code>{e['net']}</code>" for e in entries)
    ip_col = "<br>".join(f"<code>{e['ip']}</code>" for e in entries) + source_tag
    mac_col = "<br>".join(f"<code>{e['mac']}</code>" for e in entries)

    color = "#22c55e" if state == "running" else "#f59e0b" if state == "restarting" else "#64748b"
    rows.append(
        f"        <tr style='border-bottom:1px solid rgba(51,65,85,0.5);'>"
        f"<td style='padding:0.45rem 0.5rem;'><code>{c}</code></td>"
        f"<td style='padding:0.45rem 0.5rem;'><span style='color:{color};font-weight:600;'>{state}</span></td>"
        f"<td style='padding:0.45rem 0.5rem;'>{net_col}</td>"
        f"<td style='padding:0.45rem 0.5rem;'>{ip_col}</td>"
        f"<td style='padding:0.45rem 0.5rem;'>{mac_col}</td>"
        f"<td style='padding:0.45rem 0.5rem;'><code>{ports_str}</code></td>"
        f"</tr>"
    )

# Guardar caché actualizada
cache_path.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")

start_marker = "<!-- INVENTARIO_START -->"
end_marker = "<!-- INVENTARIO_END -->"

block = f"""{start_marker}
    <h2>Inventario completo de Equipos (activos y parados)</h2>
    <div style="overflow-x:auto;background:var(--card);border:1px solid var(--border);border-radius:12px;padding:0.75rem 1rem;">
      <table style="width:100%;border-collapse:collapse;font-size:0.83rem;text-align:left;">
        <thead>
          <tr style="border-bottom:1px solid var(--border);color:var(--accent);">
            <th style="padding:0.5rem;">Contenedor</th>
            <th style="padding:0.5rem;">Estado</th>
            <th style="padding:0.5rem;">Red</th>
            <th style="padding:0.5rem;">Dirección IP</th>
            <th style="padding:0.5rem;">MAC</th>
            <th style="padding:0.5rem;">Puertos Host</th>
          </tr>
        </thead>
        <tbody>
{chr(10).join(rows)}
        </tbody>
      </table>
    </div>
{end_marker}"""

text = html_path.read_text(encoding="utf-8")
if start_marker in text and end_marker in text:
    pre = text.split(start_marker)[0]
    post = text.split(end_marker)[1]
    new_text = pre + block + post
else:
    target = '<div class="subnets">'
    if target in text:
        new_text = text.replace(target, block + "\n\n    " + target, 1)
    else:
        new_text = text.replace("</body>", block + "\n</body>", 1)

html_path.write_text(new_text, encoding="utf-8")
print(f"OK: {len(rows)} equipos guardados en {html_path} (caché en {cache_path})")
PY
EOF
chmod +x /mnt/c/tmp/CS_OT/LAB/actualizar_inicio.sh