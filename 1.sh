python3 - << 'EOF'
path = "/mnt/c/tmp/CS_OT/LAB/purdue-live-twin/index.html"
with open(path, "r", encoding="utf-8") as f:
    html = f.read()

# 1. Reemplazar el botón rectangular por un único icono circular pequeño (verde/rojo)
old_btn = """      const powerBtn = (pos.id === 'purdue-live-twin') ? '' : `
        <g style="cursor:pointer" onclick="event.stopPropagation(); controlLab('${active ? 'stop' : 'start'}', '${pos.id}')">
          <rect x="${pos.x + pos.w - 50}" y="${pos.y + pos.h - 22}" width="44" height="17" rx="4"
                fill="${active ? '#7f1d1d' : '#065f46'}" stroke="${active ? '#ef4444' : '#10b981'}" stroke-width="1"/>
          <text x="${pos.x + pos.w - 28}" y="${pos.y + pos.h - 10}" text-anchor="middle"
                fill="${active ? '#fecaca' : '#6ee7b7'}" font-family="monospace" font-size="9" font-weight="700">${active ? '■ OFF' : '▶ ON'}</text>
        </g>`;"""

new_btn = """      const powerBtn = (pos.id === 'purdue-live-twin') ? '' : `
        <g style="cursor:pointer" onclick="event.stopPropagation(); controlLab('${active ? 'stop' : 'start'}', '${pos.id}')">
          <title>${active ? 'Detener ' : 'Iniciar '}${name}</title>
          <circle cx="${pos.x + pos.w - 14}" cy="${pos.y + pos.h - 14}" r="7.5"
                  fill="${active ? '#dc2626' : '#16a34a'}" stroke="#0f172a" stroke-width="1.5"/>
          <circle cx="${pos.x + pos.w - 14}" cy="${pos.y + pos.h - 14}" r="2.8" fill="#ffffff" opacity="0.9"/>
        </g>`;"""

if old_btn in html:
    html = html.replace(old_btn, new_btn, 1)
    print("[OK] Icono circular único verde/rojo aplicado en renderNodeCard")
else:
    print("[WARN] No se encontró el bloque exacto de powerBtn; revisa index.html")

# 2. Añadir overlay ligero de estado de tráfico Z0 <-> Switch <-> PLC
z0_hud = '''
<div id="z0-traffic-hud" style="position:fixed;bottom:64px;right:14px;z-index:9989;background:#0f172a;border:1px solid #334155;border-radius:8px;padding:7px 11px;font-family:monospace;font-size:11px;color:#cbd5e1;box-shadow:0 6px 18px rgba(0,0,0,0.45);">
  <span style="color:#94a3b8;font-weight:700;">TRÁFICO Z0↔SW↔PLC:</span> <span id="z0-traffic-state">Comprobando...</span>
</div>
<script>
  async function updateZ0Traffic() {
    try {
      const r = await fetch('/api/z0/traffic');
      const d = await r.json();
      const el = document.getElementById('z0-traffic-state');
      if (!el) return;
      if (d.flows && d.flows.length > 0) {
        el.innerHTML = `<span style="color:#10b981;font-weight:700;">● ${d.flows.length} flujos activos</span> (${d.sensores ? 'Sensores→SW→PLC' : ''} ${d.actuadores ? '· PLC→SW→Actuadores' : ''})`;
      } else {
        el.innerHTML = `<span style="color:#ef4444;font-weight:700;">● Sin tráfico</span> (enciende SW, PLC y Z0)`;
      }
    } catch (e) {}
  }
  setInterval(updateZ0Traffic, 2500);
  updateZ0Traffic();
</script>
'''

if "z0-traffic-hud" not in html:
    if "</body>" in html:
        html = html.replace("</body>", z0_hud + "\n</body>", 1)
    else:
        html += z0_hud
    print("[OK] Indicador en vivo de tráfico Z0<->SW<->PLC añadido")

with open(path, "w", encoding="utf-8") as f:
    f.write(html)
EOF

docker cp /mnt/c/tmp/CS_OT/LAB/purdue-live-twin/index.html purdue-live-twin:/app/index.html
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://localhost:8090/