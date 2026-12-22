# Informe Técnico de Auditoría y Defensa Activa — Zona 0/1 (Purdue)

- **Fecha:** 2026-12-22 17:25:56 | **Subred:** `10.10.10.0/24` (Nivel 0/1)
- **Normativa:** ISA/IEC 62443-3-2 / 3-3 y MITRE ATT&CK for ICS
- **Defensa Activa IPS L7:** **DESACTIVADA**

## 1. Métricas de Sesión y Estado del Reactor (`10.10.10.10`)
| Indicador | Valor | Estado |
| :--- | :---: | :--- |
| Tramas normales (`FC 03`) | 0 | Sondeo determinista `.15` y `.20` |
| Amenazas sin bloqueo | 1 | Impacto directo con Defensa OFF |
| Ataques bloqueados por IPS | 0 | Rechazo `0x86` / `0x88` / `DR 0x80` / `ERRF` |
| Nivel / Temp / Presión | 50% / 72°C / 2.6 bar | Nominal |

## 2. Cronología de Eventos Detectados
| Hora | Flujo | Protocolo | Estado | MITRE | Detalle |
| :--- | :--- | :--- | :--- | :---: | :--- |
| 17:25:43 | `10.10.10.99` -> `10.10.10.10:0` | TCP-SYN (`SCAN`) | **RECON** | `T0846` | Puertos industriales expuestos: [102, 502, 4840] |

## 3. Volcados Hexadecimales Capturados
#### Evidencia #1 — TCP-SYN (SCAN) [RECON]
```text
(sin payload — sonda TCP SYN / control interno)
```
