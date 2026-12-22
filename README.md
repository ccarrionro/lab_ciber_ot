# Laboratorio de Ciberseguridad OT / ICS — Arquitectura Purdue

Entorno virtualizado desplegado sobre **WSL2 y Docker Compose** para el diseño, segmentación, simulación, monitorización y defensa de redes industriales (**OT / ICS / SCADA**).

El proyecto reproduce una infraestructura industrial segmentada bajo el **Modelo Purdue (ISA-95 / ISA-99)** y el enfoque de **Zonas y Conductos de ISA/IEC 62443**, permitiendo estudiar el comportamiento de los protocolos industriales y validar controles de seguridad sin comprometer activos físicos en producción.

---

## 1. Arquitectura de Red y Segmentación (Modelo Purdue)

El núcleo de enrutamiento y control de acceso del laboratorio es el contenedor **`gw-purdue-fw`**, que actúa como enrutador de Capa 3 y firewall perimetral/interno con interfaces estáticas (`.254`) en cada segmento de red:

| Nivel Purdue | Red Docker | Subred | Gateway (`gw-purdue-fw`) | Activos y Función Principal |
| :--- | :--- | :--- | :--- | :--- |
| **Nivel 4 (IT)** | `purdue_it` | `10.10.4.0/24` | `10.10.4.254` | Entorno corporativo, herramientas de gestión, auditoría y simulación de tráfico externo. |
| **Nivel 3.5 (IDMZ)** | `purdue_dmz` | `10.10.35.0/24` | `10.10.35.254` | Zona Desmilitarizada Industrial: intermediación de datos, *Jump Hosts* y monitorización (**Uptime Kuma** / visor topológico). |
| **Nivel 2–3 (Control / SCADA)** | `purdue_l2` | `10.10.2.0/24` | `10.10.2.254` | Supervisión y operación de planta: estaciones **HMI / SCADA** (`n2-hmi-estacion1`), historiadores y estaciones de ingeniería. |
| **Nivel 0–1 (Campo / PLC)** | `purdue_l1` | `10.10.1.0/24` | `10.10.1.254` | Control básico y proceso físico: simuladores de **PLC** (`n1-plc-linea1`), servidores **Modbus/TCP** y variables de campo. |

### Principios de Diseño Aplicados
* **Aislamiento estricto IT/OT:** No existe comunicación directa entre `purdue_it` (Nivel 4) y `purdue_l1` / `purdue_l2` (Niveles 1–2). Todo intercambio de información debe atravesar la **IDMZ (Nivel 3.5)**.
* **Denegación por defecto (*Implicit Deny*):** Las políticas de reenvío (`FORWARD`) en `gw-purdue-fw` bloquean todo el tráfico inter-zona salvo los conductos explícitamente autorizados por IP origen, IP destino y puerto industrial.
* **Prioridad operacional OT:** Diseño orientado a preservar la **Seguridad Física (*Safety*)**, la **Disponibilidad** y la **Integridad** del proceso industrial por encima de la confidencialidad tradicional de IT (**NIST SP 800-82 Rev. 3**).

---

## 2. Fases de Desarrollo, Procesos y Pruebas Realizadas

El laboratorio se construye de forma incremental en **cuatro fases**, documentando los pasos técnicos ejecutados y las pruebas de validación asociadas a cada etapa.

### Fase 1: Infraestructura Base, Segmentación de Red y Firewall Central
**Objetivo:** Establecer las zonas de seguridad de red y garantizar el aislamiento perimetral e interno.

* **Procesos y pasos realizados:**
  1. **Definición de topología en Docker Compose:** Creación de las cuatro redes aisladas (`purdue_it`, `purdue_dmz`, `purdue_l2`, `purdue_l1`) con direccionamiento IP estático para evitar colisiones y facilitar la trazabilidad.
  2. **Despliegue del nodo cortafuegos (`gw-purdue-fw`):** Configuración de un contenedor Linux con capacidades de red (`NET_ADMIN`) conectado simultáneamente a todas las subredes Purdue y con reenvío IPv4 habilitado.
  3. **Implementación de reglas `iptables`:** Establecimiento de política por defecto `DROP` en la cadena `FORWARD`, habilitando únicamente el tráfico de retorno (`ESTABLISHED,RELATED`) y los conductos autorizados entre zonas adyacentes.
  4. **Persistencia de configuración:** Creación de scripts de arranque para asegurar que las tablas de enrutamiento y las reglas de firewall se restauren automáticamente tras reiniciar Docker o el entorno WSL2.
* **Pruebas de validación de la Fase 1:**
  * **Verificación de bloqueo directo IT hacia OT:** Ejecución de pruebas de conectividad (`ping` y apertura de sockets TCP) desde `purdue_it` hacia `purdue_l1`, confirmando el descarte de paquetes en `gw-purdue-fw`.
  * **Auditoría de políticas de firewall:** Revisión de las reglas activas en `gw-purdue-fw` para verificar la ausencia de permisos genéricos (`ANY-ANY`) y comprobar el registro (*logging*) de intentos bloqueados.
  * **Prueba de persistencia:** Reinicio completo de los contenedores y validación de que las rutas estáticas y las reglas de aislamiento permanecen operativas sin intervención manual.

---

### Fase 2: Control Básico y Simulación de Proceso Físico (Niveles 0 y 1)
**Objetivo:** Simular controladores industriales reales y validar el control de acceso sobre protocolos de campo.

* **Procesos y pasos realizados:**
  1. **Despliegue de simuladores PLC (`n1-plc-linea1`):** Puesta en marcha de servidores **Modbus/TCP (puerto 502)** en la red `purdue_l1` representando sensores, actuadores y registros de proceso.
  2. **Definición del mapa de memoria industrial:** Configuración de bloques de *Coils* (salidas digitales), *Discrete Inputs* (entradas digitales), *Holding Registers* (consignas y parámetros) e *Input Registers* (lecturas analógicas).
  3. **Restricción de conducto hacia Nivel 1:** Apertura controlada del puerto TCP 502 exclusivamente desde los equipos autorizados de supervisión en `purdue_l2`.
* **Pruebas de validación de la Fase 2:**
  * **Operación funcional de lectura y escritura:** Envío de peticiones Modbus desde un cliente autorizado utilizando códigos de función estándar (`FC 01`, `FC 03`, `FC 06` y `FC 16`), verificando la correcta actualización de valores en el PLC simulado.
  * **Prueba de acceso no autorizado:** Intento de consulta o escritura Modbus desde un contenedor ubicado en `purdue_it`, confirmando el rechazo por política de segmentación.
  * **Inspección de tramas a nivel de paquete:** Captura de tráfico en la interfaz de `purdue_l1` y análisis en **Wireshark** para verificar cabeceras MBAP, identificadores de unidad y códigos de función Modbus.

---

### Fase 3: Supervisión HMI, Operaciones de Planta y Monitorización de Estado (Niveles 2, 3 y 3.5)
**Objetivo:** Integrar la capa de operación visual del proceso y la supervisión centralizada de disponibilidad.

* **Procesos y pasos realizados:**
  1. **Despliegue de estación HMI/SCADA (`n2-hmi-estacion1`):** Configuración de interfaces gráficas de operador en `purdue_l2` conectadas mediante sondeo periódico al simulador PLC de Nivel 1.
  2. **Monitorización de disponibilidad en IDMZ:** Integración de **Uptime Kuma** en la zona de servicios para supervisar en tiempo real el estado y latencia de los nodos críticos del laboratorio.
  3. **Visor topológico de red industrial:** Incorporación de una interfaz gráfica estilo arquitectura industrial para visualizar enlaces, estados de subred y flujo entre zonas Purdue.
  4. **Separación de consultas operativas:** Configuración de acceso a paneles de supervisión desde niveles superiores a través de la IDMZ (`10.10.35.0/24`) sin exponer directamente los controladores de campo.
* **Pruebas de validación de la Fase 3:**
  * **Sincronización HMI con proceso:** Modificación de variables en el simulador de Nivel 1 y verificación de su reflejo en tiempo real en la pantalla del HMI, así como el envío de comandos de control desde el operador.
  * **Simulación de caída de servicio:** Detención controlada de un nodo de planta para verificar la detección inmediata y la generación de alerta en Uptime Kuma.
  * **Verificación de aislamiento de consultas:** Comprobación de que los usuarios en `purdue_it` acceden únicamente a los servicios publicados en `purdue_dmz` sin visibilidad directa sobre `10.10.1.0/24`.

---

### Fase 4: Visibilidad Pasiva (IDS/NDR), Hardening y Respuesta a Incidentes (SOC OT)
**Objetivo:** Incorporar detección pasiva de anomalías sin impactar en los tiempos de ciclo de planta y aplicar medidas de bastionado.

* **Procesos y pasos realizados:**
  1. **Monitorización pasiva de tráfico (concepto SPAN / Network TAP):** Captura silenciosa del tráfico que circula por `purdue_l1` y `purdue_l2` evitando escaneos activos agresivos que puedan bloquear PLCs.
  2. **Inspección Profunda de Paquetes (DPI) industrial:** Análisis de protocolos OT con **Wireshark / TShark**, **Suricata** (detección basada en firmas) y **Zeek** (telemetría estructurada en JSON) para identificar comandos críticos (como escrituras en registros o reinicios).
  3. **Correlación de eventos y mapeo MITRE ATT&CK for ICS:** Clasificación de alertas detectadas (reconocimiento activo, manipulación de parámetros de control) para su integración en un SIEM (**Wazuh / Graylog**).
  4. **Bastionado (*Hardening*) y Procedimientos Operativos (SOP):** Reducción de superficie de ataque en contenedores y servicios (mínimo privilegio, deshabilitación de servicios innecesarios y protocolos de contención en `gw-purdue-fw`).
* **Pruebas de validación de la Fase 4:**
  * **Detección de reconocimiento no autorizado:** Ejecución controlada de un escaneo de puertos hacia `purdue_l1` verificando la generación de alerta en el sensor IDS sin degradar la comunicación HMI–PLC.
  * **Detección de escritura anómala (MITRE ATT&CK ICS – *Impair Process Control*):** Envío de una trama de escritura Modbus (`FC 06` / `FC 16`) fuera del patrón normal y comprobación de la alerta DPI correspondiente.
  * **Simulacro de aislamiento de emergencia:** Aplicación de bloqueo preventivo en el conducto `purdue_dmz` <-> `purdue_l2` en `gw-purdue-fw`, verificando que la célula de control (`purdue_l1` + `purdue_l2`) sigue operando en modo isla de forma segura.

---

## 3. Marco Normativo y Estándares de Referencia

* **ISA/IEC 62443 (2-1, 3-2, 3-3):** Modelo de Zonas y Conductos, evaluación de riesgos OT y Niveles de Seguridad (SL).
* **Modelo Purdue (ISA-95 / ISA-99):** Jerarquía funcional de redes industriales y diseño de DMZ Industrial (Nivel 3.5).
* **NIST SP 800-82 Rev. 3:** *Guide to Operational Technology (OT) Security*.
* **MITRE ATT&CK for ICS:** Matriz de tácticas y técnicas aplicadas a entornos de control industrial.
* **Directiva NIS2:** Requisitos de gestión de riesgos, segmentación y resiliencia en infraestructuras críticas.

---

## 4. Lecciones Aprendidas y Troubleshooting Técnico

Durante la construcción y validación de las distintas fases del laboratorio se resolvieron retos habituales en entornos virtuales híbridos (WSL2 + Docker) y redes industriales. Esta sección documenta los problemas detectados y las soluciones implementadas.

### 4.1. Persistencia de Configuración en WSL2
* **Síntoma:** Tras reiniciar el equipo anfitrión o detener la instancia mediante `wsl --shutdown`, se pierden las rutas estáticas, las reglas volátiles de `iptables` y el reenvío de paquetes en el kernel (`net.ipv4.ip_forward`), dejando incomunicadas las zonas Purdue. Adicionalmente, alojar el proyecto en rutas montadas de Windows (`/mnt/c/...`) provoca que Git detecte cambios falsos en los permisos de ejecución de los archivos.
* **Resolución:**
  * Encapsular la activación de `net.ipv4.ip_forward=1`, el ajuste de rutas y la carga de políticas de firewall dentro del script de inicialización del contenedor **`gw-purdue-fw`** (desplegado con privilegios `NET_ADMIN`), asegurando su restauración automática en cada arranque con `docker compose up -d`.
  * Configurar `git config core.fileMode false` en el repositorio local para evitar ruido en el control de versiones entre Windows y Linux.

### 4.2. Enrutamiento Inter-Zona y Cadena `DOCKER-USER`
* **Síntoma:** Por diseño, Docker asigna la primera IP de cada subred (`.1`) como puerta de enlace predeterminada hacia el host e inserta reglas dinámicas en la cadena `FORWARD` de `iptables`. Si los nodos de planta (`purdue_l1`) o supervisión (`purdue_l2`) utilizan ese gateway por defecto en lugar de **`gw-purdue-fw` (`.254`)**, el tráfico entre subredes no atraviesa el firewall central o sufre enrutamiento asimétrico.
* **Resolución:**
  * Definir rutas estáticas explícitas en los contenedores de cada nivel apuntando a las interfaces `.254` correspondientes de `gw-purdue-fw` para el tráfico dirigido al resto de segmentos Purdue (`10.10.0.0/16`).
  * Aplicar las reglas de filtrado y la política restrictiva en la cadena **`DOCKER-USER`** (evaluada por el kernel antes que las reglas autogeneradas por Docker) e incluir reglas con objetivo `LOG` previo al `DROP` para auditar intentos de conexión bloqueados.

### 4.3. Filtrado Stateful y Granular de Modbus/TCP (Puerto 502)
* **Síntoma:** Habilitar únicamente el paso hacia el puerto `TCP 502` de forma genérica resulta insuficiente en entornos OT por dos motivos: una regla unidireccional sin seguimiento de estado bloquea las tramas de respuesta del PLC hacia el HMI, y un filtrado basado solo en puerto permite tanto lecturas de telemetría como escrituras críticas en registros.
* **Resolución:**
  * Incorporar seguimiento de estado (`-m conntrack --ctstate ESTABLISHED,RELATED`) en `gw-purdue-fw` para autorizar de forma automática el tráfico de retorno de sesiones legítimas ya establecidas.
  * Segmentar las operaciones a nivel de aplicación (inspección de cabecera MBAP y código de función Modbus) para distinguir consultas de solo lectura (`FC 01`, `FC 02`, `FC 03`, `FC 04`) frente a comandos de escritura o diagnóstico (`FC 05`, `FC 06`, `FC 08`, `FC 15`, `FC 16`), restringiendo las operaciones de escritura exclusivamente a la estación de supervisión autorizada en `purdue_l2`.

---

## 5. Matriz de Reglas de Firewall por Zonas y Conductos (`gw-purdue-fw`)

Siguiendo el modelo de **Zonas y Conductos de ISA/IEC 62443-3-2**, el contenedor **`gw-purdue-fw`** aplica una política de **denegación por defecto (*Implicit Deny*)** sobre la cadena `DOCKER-USER` / `FORWARD`. Solo se autorizan los flujos estrictamente necesarios entre zonas adyacentes, registrando (`LOG`) todo intento no autorizado antes de descartarlo (`DROP`).

| Conducto | Zona Origen | Zona Destino | Puerto / Protocolo | Acción | Justificación Técnica y Control Aplicado |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **C-00** | `ANY` | `ANY` | `ESTABLISHED,RELATED` | `ACCEPT` | Seguimiento de estado (*stateful*): permite únicamente paquetes de respuesta de sesiones legítimas ya iniciadas. |
| **C-01** | **Nivel 4 — IT**<br>`purdue_it` (`10.10.4.0/24`) | **Nivel 3.5 — IDMZ**<br>`purdue_dmz` (`10.10.35.0/24`) | `TCP 22, 443, 3001`<br>(SSH / HTTPS / HTTP) | `ACCEPT` | Acceso administrativo al *Jump Host* y consulta de paneles de estado (Uptime Kuma y visor topológico). |
| **C-02** | **Nivel 4 — IT**<br>`purdue_it` (`10.10.4.0/24`) | **Niveles 1–2 — OT**<br>`purdue_l2` / `purdue_l1` | `ANY`<br>(`IP / TCP / UDP / ICMP`) | `LOG + DROP` | **Regla de oro Purdue:** prohíbe cualquier salto directo desde la red corporativa hacia planta o control básico. |
| **C-03** | **Nivel 3.5 — IDMZ**<br>`purdue_dmz` (`10.10.35.0/24`) | **Nivel 2–3 — SCADA/HMI**<br>`purdue_l2` (`10.10.2.0/24`) | `ICMP` / `TCP 80, 443, 1880` | `ACCEPT` | Sondeo controlado de disponibilidad (*health checks*) desde Uptime Kuma y recolección de telemetría replicada. |
| **C-04** | **Nivel 3.5 — IDMZ**<br>`purdue_dmz` (`10.10.35.0/24`) | **Nivel 0–1 — Campo/PLC**<br>`purdue_l1` (`10.10.1.0/24`) | `TCP 502` / `ANY` | `LOG + DROP` | Impide que servicios expuestos en la DMZ industrial interroguen o escriban directamente sobre los PLCs. |
| **C-05** | **Nivel 2–3 — SCADA/HMI**<br>`purdue_l2` (`n2-hmi-estacion1`) | **Nivel 0–1 — Campo/PLC**<br>`purdue_l1` (`n1-plc-linea1`) | `TCP 502`<br>(Modbus/TCP) | `ACCEPT` | Sondeo operativo HMI → PLC (`FC 01–04`) y envío autorizado de consignas (`FC 06, 16`) bajo inspección pasiva. |
| **C-06** | **Nivel 0–1 — Campo/PLC**<br>`purdue_l1` (`10.10.1.0/24`) | **Niveles 3.5 y 4**<br>`purdue_dmz` / `purdue_it` | `ANY` | `LOG + DROP` | Bloquea conexiones salientes iniciadas desde controladores de campo hacia niveles superiores o redes externas. |
| **C-99** | `ANY` | `ANY` | `ANY` | `LOG + DROP` | Política residual de cierre por defecto conforme a **ISA/IEC 62443-3-3 (SR 5.1 — Segmentación de red)**. |

---

## 6. Registro de Actividad Diaria

Resumen actualizado automáticamente al finalizar cada jornada con cambios en el laboratorio (historial completo en [`CHANGELOG.md`](CHANGELOG.md)):

**2026-12-16 (08:42):**
- **Modificado:** `.gitignore`
- **Modificado:** `1.sh`
- **Nuevo:** `scripts/`

---

## Ampliación Fase 1: Segmentación Avanzada y Protocolos Industriales

Para alinear la base de red con los estándares industriales actuales (**ISA/IEC 62443-3-2 / 3-3**), se incorpora el despliegue modular `docker-compose.fase1-pro.yml` junto con políticas L7 en `firewall/apply_fase1_pro_rules.sh`:

* **Zona SIS (`purdue_sis` — `10.10.0.0/24`):** Aislamiento estricto del Sistema Instrumentado de Seguridad (`n1-sis-seguridad`), autorizando únicamente lectura de estado (`FC 03`) y bloqueando cualquier comando de escritura (`C-08`).
* **Filtrado DPI L7 en Modbus/TCP (`iptables -m u32`):** Separación granular entre códigos de función de **lectura** (`FC 01–04`, permitidos desde supervisión `purdue_l2`) y **escritura** (`FC 05, 06, 15, 16`, restringidos exclusivamente a `n2-hmi-estacion1` en `10.10.2.10`).
* **Soporte Multiprotocolo (`n1-plc-multiprotocolo` — `10.10.1.20`):** Conductos específicos y auditables para **OPC UA (`TCP 4840`)** y **Siemens S7comm / ISO-on-TCP (`TCP 102`)**.
* **Bastión SRA en IDMZ (`z0-bastion-sra` — `10.10.35.10`):** Servidor de salto en Nivel 3.5 como único punto autorizado para administrar nodos de Nivel 2 desde la red corporativa.

### Puesta en marcha y validación de la Fase 1 Reforzada

```bash
# Levantar los nuevos servicios de Fase 1 junto con la infraestructura base
docker compose -f docker-compose.yml -f docker-compose.fase1-pro.yml up -d

# Aplicar políticas DPI L7, aislamiento SIS y reglas SRA en gw-purdue-fw
bash firewall/apply_fase1_pro_rules.sh

# Ejecutar pruebas desde la estación HMI autorizada (n2-hmi-estacion1)
docker cp scripts/validate_fase1_pro.py n2-hmi-estacion1:/tmp/validate_fase1_pro.py
docker exec n2-hmi-estacion1 python3 /tmp/validate_fase1_pro.py
```

---

## Estudio de Campo Zona 0/1 (`zona0-analisis`)

Entorno aislado con los 6 servicios esenciales para analizar protocolos industriales (`Modbus/TCP`, `OPC UA`, `S7comm`) mediante TAP virtual, **Wireshark Web** (`:3000`) y detección pasiva **Suricata + EveBox** (`:5636`):

```bash
# Activar exclusivamente Zona 0/1 (apaga zonas superiores)
bash scripts/switch_zone.sh zona0

# Simular escenarios de incidente sobre el PLC (10.10.10.10)
docker exec z0-atacante-ot python3 /opt/simulador_ataques.py recon
docker exec z0-atacante-ot python3 /opt/simulador_ataques.py tamper
docker exec z0-atacante-ot python3 /opt/simulador_ataques.py fc08
docker exec z0-atacante-ot python3 /opt/simulador_ataques.py s7opcua

### Consola Visual de Simulación de Amenazas y Análisis de Tráfico (`:8080`)
El contenedor `z0-atacante-ot` (`10.10.10.99`) ejecuta la interfaz web **`http://localhost:8080`** para lanzar incidentes en un clic o activar el **Piloto Automático**, visualizando en tiempo real:
* Telemetría física del reactor (Nivel, Temperatura y Presión) con gráfica temporal.
* Registro vivo de tramas industriales con inspección hexadecimal/ASCII.
* Enlaces directos a **Wireshark Web (`:3000`)**, **EveBox IDS (`:5636`)** y **FUXA SCADA (`:1881`)**.

---

### Defensa Activa OT e Informes Técnicos Automatizados (`:8080`)
Desde **`http://localhost:8080`** es posible activar en caliente la **Defensa Activa (IPS / DPI L7)** del PLC (`10.10.10.10`) y exportar informes técnicos de auditoría a **`docs/informe_auditoria_zona0_*.md`** con cronología de incidentes, mapeo MITRE ATT&CK for ICS y volcados hexadecimales.

**2026-12-17 (08:58):**
- **Modificado:** `.gitignore`
- **Modificado:** `docker-compose.fase1-pro.yml`
- **Modificado:** `firewall/apply_fase1_pro_rules.sh`
- **Modificado:** `scripts/validate_fase1_pro.py`
- **Nuevo:** `docs/`
- **Nuevo:** `scripts/switch_zone.sh`

**2026-12-21 (21:00):**
- **Modificado:** `purdue-live-twin/index.html`
- **Modificado:** `purdue-live-twin/server.py`
- **Nuevo:** `1.sh`
- **Nuevo:** `purdue-live-twin/index.html.bak_inline_btn`
- **Nuevo:** `purdue-live-twin/index.html.bak_replicas`
- **Nuevo:** `purdue-live-twin/server.py.bak_autostart`
- **Nuevo:** `purdue-live-twin/server.py.bak_replicas`
- **Nuevo:** `replicas_ot/zona0/`

**2026-12-22 (21:00):**
- **Modificado:** `1.sh`
- **Modificado:** `fase3-scada-hmi-oss/docker-compose.yml`
- **Modificado:** `zona0-analisis/consola_visual_ot.py`
- **Modificado:** `zona0-analisis/docker-compose.yml`
- **Nuevo:** `actualizar_inicio.sh`
- **Nuevo:** `backup_20261222/`
- **Nuevo:** `docs/entregable_s1.pdf`
- **Nuevo:** `docs/informe_auditoria_zona0_20261222_171933.md`
- **Nuevo:** `docs/informe_auditoria_zona0_20261222_172556.md`
- **Nuevo:** `docs/informe_auditoria_zona0_20261222_173428.md`
- **Nuevo:** `inicio.html`
- **Nuevo:** `inventario_cache.json`
- **Nuevo:** `inventario_lab.csv`
- **Nuevo:** `start_all_lab.sh`
- **Nuevo:** `start_ntopng.sh`
- **Nuevo:** `stop_all_lab.sh`
