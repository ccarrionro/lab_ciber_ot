
---

## Arquitectura de redes del laboratorio (10.10.x vs 10.20.x)

El laboratorio ejecuta **dos entornos independientes** en Docker para evitar conflictos de direccionamiento IP y permitir pruebas aisladas de ataque/detección:

| Entorno / Red Docker | Subred IP | Propósito y contenido principal |
| :--- | :--- | :--- |
| **`purdue_l1`** | `10.10.10.0/24` | Stack **Purdue** (Fases 1–3): PLCs y control de Nivel 1 |
| **`purdue_dmz`** | `10.10.30.0/24` | Stack **Purdue** (IDMZ): Historian (`.11`), Node-RED (`.12`) |
| **`zona0-analisis_zona0_campo`** | `10.20.10.0/24` | Stack **Zona 0 / Análisis OT**: `z0-plc-proceso` (`.10`), `z0-atacante-ot`, `z0-suricata`, `z0-fuxa-hmi` |

### ¿Por qué existen `10.10.x.0/24` y `10.20.10.0/24`?
* **`10.10.x.0/24`** modela la arquitectura **Purdue** completa (niveles de control e IDMZ).
* **`10.20.10.0/24`** pertenece a **`zona0-analisis`**, un entorno aislado dedicado a prácticas de tráfico industrial, inyección y detección con Suricata/Wireshark.

### Monitorización en Wireshark Web y `ntopng-ot`
Para inspeccionar el tráfico de **ambos entornos** desde una sola herramienta, tanto **`ntopng-ot`** (`:3002`) como **`z0-wireshark-web`** (`:3000`, con `CUSTOM_HTTPS_PORT=3006`) se ejecutan en **`network_mode: "host"`**, lo que permite seleccionar directamente las interfaces bridge (`br-<id>`) correspondientes a cada red Docker.

Para consultar en cualquier momento qué bridge `br-<id>` corresponde a cada red:
```bash
docker network ls -q | xargs docker network inspect -f '{{.Name}} -> {{range .IPAM.Config}}{{.Subnet}}{{end}}  (br-{{printf "%.12s" .Id}})' | grep -E "purdue|zona0"

---

## Arquitectura de redes del laboratorio (10.10.x vs 10.20.x)

El laboratorio ejecuta **dos entornos independientes** en Docker para evitar conflictos de direccionamiento IP y permitir pruebas aisladas de ataque/detección:

| Entorno / Red Docker | Subred IP | Propósito y contenido principal |
| :--- | :--- | :--- |
| **`purdue_l1`** | `10.10.10.0/24` | Stack **Purdue** (Fases 1–3): PLCs y control de Nivel 1 |
| **`purdue_dmz`** | `10.10.30.0/24` | Stack **Purdue** (IDMZ): Historian (`.11`), Node-RED (`.12`) |
| **`zona0-analisis_zona0_campo`** | `10.20.10.0/24` | Stack **Zona 0 / Análisis OT**: `z0-plc-proceso` (`.10`), `z0-atacante-ot`, `z0-suricata`, `z0-fuxa-hmi` |

### ¿Por qué existen `10.10.x.0/24` y `10.20.10.0/24`?
* **`10.10.x.0/24`** modela la arquitectura **Purdue** completa (niveles de control e IDMZ).
* **`10.20.10.0/24`** pertenece a **`zona0-analisis`**, un entorno aislado dedicado a prácticas de tráfico industrial, inyección y detección con Suricata/Wireshark.

### Monitorización en Wireshark Web y `ntopng-ot`
Para inspeccionar el tráfico de **ambos entornos** desde una sola herramienta, tanto **`ntopng-ot`** (`:3002`) como **`z0-wireshark-web`** (`:3000`, con `CUSTOM_HTTPS_PORT=3006`) se ejecutan en **`network_mode: "host"`**, lo que permite seleccionar directamente las interfaces bridge (`br-<id>`) correspondientes a cada red Docker.

Para consultar en cualquier momento qué bridge `br-<id>` corresponde a cada red:
```bash
docker network ls -q | xargs docker network inspect -f '{{.Name}} -> {{range .IPAM.Config}}{{.Subnet}}{{end}}  (br-{{printf "%.12s" .Id}})' | grep -E "purdue|zona0"
