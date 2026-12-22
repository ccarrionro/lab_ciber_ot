# Informe Técnico de Auditoría y Defensa Activa — Zona 0/1 (Purdue)

- **Fecha:** 2026-12-22 17:34:28 | **Subred:** `10.10.10.0/24` (Nivel 0/1)
- **Normativa:** ISA/IEC 62443-3-2 / 3-3 y MITRE ATT&CK for ICS
- **Defensa Activa IPS L7:** **DESACTIVADA**

## 1. Métricas de Sesión y Estado del Reactor (`10.10.10.10`)
| Indicador | Valor | Estado |
| :--- | :---: | :--- |
| Tramas normales (`FC 03`) | 0 | Sondeo determinista `.15` y `.20` |
| Amenazas sin bloqueo | 5 | Impacto directo con Defensa OFF |
| Ataques bloqueados por IPS | 0 | Rechazo `0x86` / `0x88` / `DR 0x80` / `ERRF` |
| Nivel / Temp / Presión | 48% / 75°C / 2.4 bar | Nominal |

## 2. Cronología de Eventos Detectados
| Hora | Flujo | Protocolo | Estado | MITRE | Detalle |
| :--- | :--- | :--- | :--- | :---: | :--- |
| 17:34:13 | `10.10.10.99` -> `10.10.10.10:0` | TCP-SYN (`SCAN`) | **RECON** | `T0846` | Puertos industriales expuestos: [102, 502, 4840] |
| 17:34:13 | `10.10.10.99` -> `10.10.10.10:502` | Modbus/TCP (`FC 06`) | **CRITICO** | `T0855` | Write Single Register -> Reg[1]=185C aceptado sin auth |
| 17:34:22 | `10.10.10.99` -> `10.10.10.10:502` | Modbus/TCP (`FC 08`) | **ALTA** | `T0816` | Comando diagnóstico Modbus FC 08 ejecutado |
| 17:34:24 | `10.10.10.99` -> `10.10.10.10:102` | S7comm/COTP (`CC 0xD0`) | **MEDIA** | `T0888` | Sesión ISO-on-TCP abierta sin protección de CPU |
| 17:34:24 | `10.10.10.99` -> `10.10.10.10:4840` | OPC UA (`ACKF`) | **MEDIA** | `T0801` | Handshake OPC UA anónimo aceptado sin certificado X.509 |

## 3. Volcados Hexadecimales Capturados
#### Evidencia #1 — TCP-SYN (SCAN) [RECON]
```text
(sin payload — sonda TCP SYN / control interno)
```

#### Evidencia #2 — Modbus/TCP (FC 06) [CRITICO]
```text
0000: 00 65 00 00 00 06 01 06 00 01 00 B9              |.e..........|
```

#### Evidencia #3 — Modbus/TCP (FC 08) [ALTA]
```text
0000: 00 66 00 00 00 06 01 08 00 00 00 00              |.f..........|
```

#### Evidencia #4 — S7comm/COTP (CC 0xD0) [MEDIA]
```text
0000: 03 00 00 0B 06 D0 00 00 00 01 00                 |...........|
```

#### Evidencia #5 — OPC UA (ACKF) [MEDIA]
```text
0000: 41 43 4B 46 1C 00 00 00 00 00 00 00 00 00 01 00  |ACKF............|
0010: 00 00 01 00 00 00 00 01 00 00 00 00              |............|
```
