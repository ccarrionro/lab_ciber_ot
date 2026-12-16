cat << 'EOF' > /mnt/c/tmp/CS_OT/LAB/purdue-live-twin/index.html
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Gemelo Digital OT — Estado y Tráfico en Tiempo Real</title>
  <style>
    :root {
      --bg: #0b1120;
      --panel: #111827;
      --border: #1f2937;
      --text: #f3f4f6;
      --muted: #9ca3af;
      --green: #10b981;
      --red: #ef4444;
      --amber: #f59e0b;
      --blue: #3b82f6;
      --purple: #8b5cf6;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background: var(--bg);
      color: var(--text);
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      padding: 14px;
    }
    header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 18px;
      margin-bottom: 12px;
      flex-wrap: wrap;
      gap: 10px;
    }
    .title-group h1 { font-size: 17px; font-weight: 700; letter-spacing: 0.3px; }
    .title-group p { font-size: 12px; color: var(--muted); margin-top: 2px; }
    .kpis { display: flex; gap: 14px; align-items: center; flex-wrap: wrap; }
    .kpi {
      background: #0f172a;
      border: 1px solid var(--border);
      padding: 6px 12px;
      border-radius: 8px;
      font-size: 12px;
    }
    .kpi strong { font-size: 14px; margin-left: 4px; }
    .pulse-dot {
      display: inline-block; width: 9px; height: 9px; border-radius: 50%;
      background: var(--green); margin-right: 6px;
      box-shadow: 0 0 8px var(--green);
      animation: blink 1.5s infinite;
    }
    @keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }
    @keyframes flowDash { to { stroke-dashoffset: -24; } }
    .traffic-active {
      stroke-dasharray: 8 4;
      animation: flowDash 0.7s linear infinite;
    }
    .diagram-card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px;
      margin-bottom: 12px;
      overflow-x: auto;
    }
    svg { width: 100%; min-width: 1040px; height: auto; display: block; }
    .node-box { cursor: pointer; transition: opacity 0.2s; }
    .node-box:hover { opacity: 0.88; }
    .bottom-grid {
      display: grid;
      grid-template-columns: 1fr 1.45fr;
      gap: 12px;
    }
    @media (max-width: 1024px) { .bottom-grid { grid-template-columns: 1fr; } }
    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 14px;
    }
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
      gap: 8px;
      flex-wrap: wrap;
    }
    .card-header h2 { font-size: 14px; font-weight: 700; }
    .filters button {
      background: #1e293b;
      color: var(--text);
      border: 1px solid #334155;
      padding: 4px 9px;
      border-radius: 6px;
      font-size: 11px;
      cursor: pointer;
    }
    .filters button.active { background: var(--blue); border-color: var(--blue); font-weight: 600; }
    table { width: 100%; border-collapse: collapse; font-size: 12px; }
    th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid #1f2937; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
    th { color: var(--muted); font-family: system-ui, sans-serif; font-weight: 600; font-size: 11px; }
    .badge {
      padding: 2px 6px; border-radius: 4px; font-size: 10px; font-weight: 700;
    }
    .b-modbus { background: rgba(245,158,11,0.2); color: #fbbf24; }
    .b-http { background: rgba(59,130,246,0.2); color: #60a5fa; }
    .b-icmp { background: rgba(16,185,129,0.2); color: #34d399; }
    .b-drop { background: rgba(239,68,68,0.2); color: #f87171; }
    .scroll-box { max-height: 250px; overflow-y: auto; }
  </style>
</head>
<body>
  <header>
    <div class="title-group">
      <h1><span class="pulse-dot"></span>GEMELO DIGITAL OT — SUPERVISIÓN EN TIEMPO REAL (ARQUITECTURA PURDUE)</h1>
      <p>Topología viva, estado de contenedores Docker, métricas de enlace y captura de paquetes en gw-purdue-fw</p>
    </div>
    <div class="kpis">
      <div class="kpi">Nodos Activos: <strong id="kpi-active" style="color:var(--green)">--/18</strong></div>
      <div class="kpi">Tráfico Total FW: <strong id="kpi-pps" style="color:var(--blue)">0.0 pps</strong></div>
      <div class="kpi">Último sondeo: <strong id="kpi-time">--:--:--</strong></div>
    </div>
  </header>

  <div class="diagram-card">
    <svg id="purdue-svg" viewBox="0 0 1160 760" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <marker id="arr-g" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M0 1 L10 5 L0 9 z" fill="#10b981"/>
        </marker>
        <marker id="arr-b" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M0 1 L10 5 L0 9 z" fill="#3b82f6"/>
        </marker>
        <marker id="arr-a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M0 1 L10 5 L0 9 z" fill="#f59e0b"/>
        </marker>
        <marker id="arr-p" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M0 1 L10 5 L0 9 z" fill="#8b5cf6"/>
        </marker>
      </defs>

      <!-- ZONA N4 -->
      <rect x="16" y="14" width="760" height="122" rx="10" fill="#8b5cf6" fill-opacity="0.08" stroke="#8b5cf6" stroke-width="1.8"/>
      <text x="32" y="36" fill="#a78bfa" font-size="13" font-weight="700">NIVEL 4 — RED CORPORATIVA IT (purdue_it · 10.10.40.0/24)</text>
      <g id="zone-N4"></g>
      <line id="link-eth3" x1="776" y1="75" x2="862" y2="75" stroke="#8b5cf6" stroke-width="3" marker-start="url(#arr-p)" marker-end="url(#arr-p)"/>
      <text id="lbl-eth3" x="819" y="64" text-anchor="middle" fill="#c4b5fd" font-family="monospace" font-size="11">0.0 pps</text>

      <!-- ZONA N3 DMZ -->
      <rect x="16" y="150" width="760" height="196" rx="10" fill="#3b82f6" fill-opacity="0.08" stroke="#3b82f6" stroke-width="1.8"/>
      <text x="32" y="172" fill="#60a5fa" font-size="13" font-weight="700">NIVEL 3 — DMZ OT / OPERACIONES SCADA (purdue_dmz · 10.10.30.0/24)</text>
      <g id="zone-N3"></g>
      <line id="link-eth2" x1="776" y1="248" x2="862" y2="248" stroke="#3b82f6" stroke-width="3" marker-start="url(#arr-b)" marker-end="url(#arr-b)"/>
      <text id="lbl-eth2" x="819" y="237" text-anchor="middle" fill="#93c5fd" font-family="monospace" font-size="11">0.0 pps</text>

      <!-- ZONA N2 -->
      <rect x="16" y="360" width="760" height="164" rx="10" fill="#10b981" fill-opacity="0.08" stroke="#10b981" stroke-width="1.8"/>
      <text x="32" y="382" fill="#34d399" font-size="13" font-weight="700">NIVEL 2 — SUPERVISIÓN HMI E INGENIERÍA (purdue_l2 · 10.10.20.0/24)</text>
      <g id="zone-N2"></g>
      <line id="link-eth1" x1="776" y1="442" x2="862" y2="442" stroke="#10b981" stroke-width="3" marker-start="url(#arr-g)" marker-end="url(#arr-g)"/>
      <text id="lbl-eth1" x="819" y="431" text-anchor="middle" fill="#6ee7b7" font-family="monospace" font-size="11">0.0 pps</text>

      <!-- ZONA N1 / Z0 -->
      <rect x="16" y="538" width="760" height="206" rx="10" fill="#f59e0b" fill-opacity="0.08" stroke="#f59e0b" stroke-width="1.8"/>
      <text x="32" y="560" fill="#fbbf24" font-size="13" font-weight="700">NIVEL 1 Y ZONA 0 — CONTROL PLC Y CAMPO (purdue_l1 · 10.10.10.0/24)</text>
      <!-- Bus Switch Industrial -->
      <line x1="255" y1="642" x2="758" y2="642" stroke="#f59e0b" stroke-width="2" stroke-dasharray="5 3"/>
      <g id="zone-N1Z0"></g>
      <line id="link-eth0" x1="776" y1="642" x2="862" y2="642" stroke="#f59e0b" stroke-width="3" marker-start="url(#arr-a)" marker-end="url(#arr-a)"/>
      <text id="lbl-eth0" x="819" y="631" text-anchor="middle" fill="#fcd34d" font-family="monospace" font-size="11">0.0 pps</text>

      <!-- FIREWALL CENTRAL gw-purdue-fw -->
      <rect id="fw-box" x="864" y="14" width="280" height="730" rx="10" fill="#0f172a" stroke="#38bdf8" stroke-width="2"/>
      <circle id="fw-led" cx="886" cy="38" r="7" fill="#10b981"/>
      <text x="902" y="43" fill="#f8fafc" font-size="15" font-weight="700">gw-purdue-fw</text>
      <text id="fw-status-lbl" x="1130" y="43" text-anchor="end" fill="#10b981" font-family="monospace" font-size="12" font-weight="700">ACTIVO</text>
      <text x="880" y="62" fill="#94a3b8" font-size="11">Enrutador L3 + Firewall (iptables-nft)</text>

      <!-- Interfaces del Firewall -->
      <rect x="878" y="74" width="252" height="44" rx="6" fill="#8b5cf6" fill-opacity="0.16" stroke="#8b5cf6"/>
      <text x="888" y="93" fill="#e9d5ff" font-family="monospace" font-size="12" font-weight="700">eth3 · 10.10.40.254 (N4)</text>
      <text id="stat-eth3" x="888" y="110" fill="#cbd5e1" font-family="monospace" font-size="11">0.0 kbps | 0.0 pps</text>

      <rect x="878" y="226" width="252" height="44" rx="6" fill="#3b82f6" fill-opacity="0.16" stroke="#3b82f6"/>
      <text x="888" y="245" fill="#dbeafe" font-family="monospace" font-size="12" font-weight="700">eth2 · 10.10.30.254 (N3)</text>
      <text id="stat-eth2" x="888" y="262" fill="#cbd5e1" font-family="monospace" font-size="11">0.0 kbps | 0.0 pps</text>

      <rect x="878" y="420" width="252" height="44" rx="6" fill="#10b981" fill-opacity="0.16" stroke="#10b981"/>
      <text x="888" y="439" fill="#d1fae5" font-family="monospace" font-size="12" font-weight="700">eth1 · 10.10.20.254 (N2)</text>
      <text id="stat-eth1" x="888" y="456" fill="#cbd5e1" font-family="monospace" font-size="11">0.0 kbps | 0.0 pps</text>

      <rect x="878" y="620" width="252" height="44" rx="6" fill="#f59e0b" fill-opacity="0.16" stroke="#f59e0b"/>
      <text x="888" y="639" fill="#fef3c7" font-family="monospace" font-size="12" font-weight="700">eth0 · 10.10.10.254 (N1/Z0)</text>
      <text id="stat-eth0" x="888" y="656" fill="#cbd5e1" font-family="monospace" font-size="11">0.0 kbps | 0.0 pps</text>

      <!-- Estado de segmentación IEC 62443 -->
      <rect x="878" y="132" width="252" height="78" rx="6" fill="#ef4444" fill-opacity="0.12" stroke="#ef4444" stroke-dasharray="4 3"/>
      <text x="888" y="151" fill="#fca5a5" font-size="11" font-weight="700">AISLAMIENTO N4 <-> N1/N2</text>
      <text x="888" y="169" fill="#e2e8f0" font-family="monospace" font-size="11">IT Corporativo aislado de PLC</text>
      <text x="888" y="187" fill="#e2e8f0" font-family="monospace" font-size="11">Acceso permitido vía DMZ N3</text>

      <rect x="878" y="286" width="252" height="118" rx="6" fill="#1e293b" stroke="#334155"/>
      <text x="888" y="305" fill="#93c5fd" font-size="11" font-weight="700">CONDUCTOS ACTIVOS PURDUE</text>
      <text x="888" y="324" fill="#e2e8f0" font-family="monospace" font-size="11">N3 Node-RED -> N1 :502 (Modbus)</text>
      <text x="888" y="342" fill="#e2e8f0" font-family="monospace" font-size="11">N2 FUXA     -> N1 :502 (Modbus)</text>
      <text x="888" y="360" fill="#e2e8f0" font-family="monospace" font-size="11">N3 Kuma     -> Todas (ICMP/TCP)</text>
      <text x="888" y="378" fill="#e2e8f0" font-family="monospace" font-size="11">Host WSL2   -> raw + DOCKER-USER</text>

      <rect x="878" y="482" width="252" height="120" rx="6" fill="#1e293b" stroke="#334155"/>
      <text x="888" y="501" fill="#6ee7b7" font-size="11" font-weight="700">PUERTOS EXPUESTOS (LOCALHOST)</text>
      <text x="888" y="520" fill="#e2e8f0" font-family="monospace" font-size="11">:3001 Uptime Kuma | :1880 Node-RED</text>
      <text x="888" y="538" fill="#e2e8f0" font-family="monospace" font-size="11">:1881 FUXA HMI    | :8082 Historian</text>
      <text x="888" y="556" fill="#e2e8f0" font-family="monospace" font-size="11">:8081 HMI Sim     | :8090 Live Twin</text>
      <text x="888" y="576" fill="#94a3b8" font-family="monospace" font-size="10">Filtro activo: <tspan id="active-filter-lbl" fill="#38bdf8">TODOS</tspan></text>
    </svg>
  </div>

  <div class="bottom-grid">
    <div class="card">
      <div class="card-header">
        <h2>Reglas de Filtrado y Contadores (iptables-nft FORWARD)</h2>
      </div>
      <div class="scroll-box">
        <table>
          <thead>
            <tr><th>Acción</th><th>Paquetes</th><th>Bytes</th><th>Origen</th><th>Destino</th></tr>
          </thead>
          <tbody id="fw-table"></tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h2>Tráfico en Tiempo Real (gw-purdue-fw)</h2>
        <div class="filters">
          <button class="active" onclick="setFilter('ALL', this)">Todos</button>
          <button onclick="setFilter('MODBUS-TCP', this)">Modbus :502</button>
          <button onclick="setFilter('HTTP', this)">SCADA / HMI</button>
          <button onclick="setFilter('ICMP', this)">ICMP</button>
        </div>
      </div>
      <div class="scroll-box">
        <table>
          <thead>
            <tr><th>Hora</th><th>IF</th><th>Protocolo</th><th>Origen</th><th>Destino</th><th>Detalle</th></tr>
          </thead>
          <tbody id="pkt-table"></tbody>
        </table>
      </div>
    </div>
  </div>

  <script>
    let currentFilter = 'ALL';
    let selectedNodeIp = null;

    const LAYOUT = {
      N4: [
        { id: 'n4-erp-mes', x: 32, y: 48, w: 355, h: 72 },
        { id: 'n4-admin-it', x: 405, y: 48, w: 355, h: 72 }
      ],
      N3: [
        { id: 'n3-nodered-scada', x: 32, y: 184, w: 234, h: 70 },
        { id: 'n3-historian-sim', x: 279, y: 184, w: 234, h: 70 },
        { id: 'n3-uptime-kuma', x: 526, y: 184, w: 234, h: 70 },
        { id: 'n3-historian', x: 32, y: 264, w: 355, h: 68 },
        { id: 'n3-jump-host', x: 405, y: 264, w: 355, h: 68 }
      ],
      N2: [
        { id: 'n2-fuxa-hmi', x: 32, y: 394, w: 355, h: 54 },
        { id: 'n2-hmi-sim', x: 405, y: 394, w: 355, h: 54 },
        { id: 'n2-hmi-estacion1', x: 32, y: 458, w: 355, h: 54 },
        { id: 'n2-eng-workstation', x: 405, y: 458, w: 355, h: 54 }
      ],
      N1Z0: [
        { id: 'n1-sw-industrial', x: 32, y: 576, w: 222, h: 152 },
        { id: 'n1-plc-sim', x: 272, y: 574, w: 238, h: 52 },
        { id: 'n1-plc-linea1', x: 524, y: 574, w: 236, h: 52 },
        { id: 'z0-celda-proceso', x: 272, y: 678, w: 156, h: 52 },
        { id: 'z0-sensores-sim', x: 438, y: 678, w: 156, h: 52 },
        { id: 'z0-actuadores-sim', x: 604, y: 678, w: 156, h: 52 }
      ]
    };

    function setFilter(f, btn) {
      currentFilter = f;
      selectedNodeIp = null;
      document.getElementById('active-filter-lbl').textContent = f;
      document.querySelectorAll('.filters button').forEach(b => b.classList.remove('active'));
      if (btn) btn.classList.add('active');
    }

    function toggleNodeFilter(ip, name) {
      if (selectedNodeIp === ip) {
        selectedNodeIp = null;
        document.getElementById('active-filter-lbl').textContent = currentFilter;
      } else {
        selectedNodeIp = ip;
        document.getElementById('active-filter-lbl').textContent = name + ' (' + ip + ')';
      }
    }

    function renderNodeCard(node, pos) {
      const active = node && node.active;
      const stroke = active ? '#10b981' : '#ef4444';
      const fill = active ? '#0f172a' : '#2a1215';
      const badgeText = active ? 'ACTIVO' : 'INACTIVO';
      const ip = node ? node.ip : '';
      const name = node ? node.name : pos.id;
      const sub = node ? `${ip} · ${node.port}` : '';

      return `
        <g class="node-box" onclick="toggleNodeFilter('${ip}', '${name}')">
          <rect x="${pos.x}" y="${pos.y}" width="${pos.w}" height="${pos.h}" rx="7" fill="${fill}" stroke="${stroke}" stroke-width="1.6"/>
          <circle cx="${pos.x + 14}" cy="${pos.y + 18}" r="5.5" fill="${stroke}"/>
          <text x="${pos.x + 26}" y="${pos.y + 22}" fill="#f8fafc" font-size="12" font-weight="700">${name}</text>
          <text x="${pos.x + pos.w - 10}" y="${pos.y + 21}" text-anchor="end" fill="${stroke}" font-family="monospace" font-size="10" font-weight="700">${badgeText}</text>
          <text x="${pos.x + 14}" y="${pos.y + 41}" fill="#94a3b8" font-family="monospace" font-size="11">${sub}</text>
        </g>
      `;
    }

    async function refresh() {
      try {
        const res = await fetch('/api/state');
        const data = await res.json();
        const nodes = data.nodes || {};

        let activeCount = 0;
        Object.values(nodes).forEach(n => { if (n.active) activeCount++; });
        document.getElementById('kpi-active').textContent = `${activeCount}/18`;
        document.getElementById('kpi-time').textContent = data.timestamp || '--:--:--';

        // Render zonas
        document.getElementById('zone-N4').innerHTML = LAYOUT.N4.map(p => renderNodeCard(nodes[p.id], p)).join('');
        document.getElementById('zone-N3').innerHTML = LAYOUT.N3.map(p => renderNodeCard(nodes[p.id], p)).join('');
        document.getElementById('zone-N2').innerHTML = LAYOUT.N2.map(p => renderNodeCard(nodes[p.id], p)).join('');
        document.getElementById('zone-N1Z0').innerHTML = LAYOUT.N1Z0.map(p => renderNodeCard(nodes[p.id], p)).join('');

        // Firewall status
        const fw = nodes['gw-purdue-fw'];
        const fwActive = fw && fw.active;
        document.getElementById('fw-led').setAttribute('fill', fwActive ? '#10b981' : '#ef4444');
        document.getElementById('fw-box').setAttribute('stroke', fwActive ? '#38bdf8' : '#ef4444');
        const fwLbl = document.getElementById('fw-status-lbl');
        fwLbl.textContent = fwActive ? 'ACTIVO' : 'INACTIVO';
        fwLbl.setAttribute('fill', fwActive ? '#10b981' : '#ef4444');

        // Interfaces & Links
        let totalPps = 0;
        ['eth0', 'eth1', 'eth2', 'eth3'].forEach(ifn => {
          const st = (data.interfaces || {})[ifn] || { kbps: 0, pps: 0 };
          totalPps += st.pps;
          document.getElementById(`stat-${ifn}`).textContent = `${st.kbps} kbps | ${st.pps} pps`;
          document.getElementById(`lbl-${ifn}`).textContent = `${st.pps} pps`;
          const link = document.getElementById(`link-${ifn}`);
          if (st.pps > 0.2) link.classList.add('traffic-active');
          else link.classList.remove('traffic-active');
        });
        document.getElementById('kpi-pps').textContent = `${totalPps.toFixed(1)} pps`;

        // Tabla Firewall
        const fwBody = document.getElementById('fw-table');
        fwBody.innerHTML = (data.fw_rules || []).map(r => {
          const cls = r.target === 'DROP' ? 'b-drop' : 'b-icmp';
          return `<tr>
            <td><span class="badge ${cls}">${r.target}</span></td>
            <td>${r.pkts}</td>
            <td>${r.bytes}</td>
            <td>${r.src}</td>
            <td>${r.dst}</td>
          </tr>`;
        }).join('') || '<tr><td colspan="5" style="color:#9ca3af">Política por defecto ACCEPT activa</td></tr>';

        // Tabla Paquetes en Tiempo Real
        const pkts = (data.packets || []).filter(p => {
          if (selectedNodeIp && !p.src.startsWith(selectedNodeIp) && !p.dst.startsWith(selectedNodeIp)) return false;
          if (currentFilter === 'ALL') return true;
          if (currentFilter === 'HTTP') return p.proto.includes('1880') || p.proto.includes('1881') || p.proto.includes('808') || p.proto.includes('3001');
          return p.proto === currentFilter;
        });

        document.getElementById('pkt-table').innerHTML = pkts.map(p => {
          let cls = 'b-http';
          if (p.proto === 'MODBUS-TCP') cls = 'b-modbus';
          else if (p.proto === 'ICMP') cls = 'b-icmp';
          return `<tr>
            <td>${p.time}</td>
            <td>${p.iface}</td>
            <td><span class="badge ${cls}">${p.proto}</span></td>
            <td>${p.src}</td>
            <td>${p.dst}</td>
            <td style="color:#9ca3af">${p.info}</td>
          </tr>`;
        }).join('') || '<tr><td colspan="6" style="color:#9ca3af">Esperando paquetes en gw-purdue-fw...</td></tr>';
      } catch (e) {
        console.error(e);
      }
    }

    refresh();
    setInterval(refresh, 1500);
  </script>
</body>
</html>
EOF