#!/usr/bin/env python3
"""
Agente local de programacion y seguimiento de formacion continua OT/ICS.
Genera actividades diarias, lleva progreso en JSON y exporta calendario .ics.
"""
import argparse
import datetime as dt
import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, "progreso_formacion_ot.json")
ICS_FILE = os.path.join(BASE_DIR, "plan_formacion_ot.ics")

# Curriculo modular (20 semanas -> 100 sesiones de Lunes a Viernes)
FASE_PLAN = [
    ("Fase 1: Núcleo 62443 y Activos OT", [
        ("Teoría", "ISA/IEC 62443-1-1: Tríada AIC vs CIA y roles (Owner, Integrator, Supplier)", "Leer ISAGCA Quick Start Guide"),
        ("Teoría", "Diferencias entre SL-T (objetivo), SL-C (capacidad) y SL-A (alcanzado)", "Anotar ejemplos para PLC Modbus"),
        ("Lab", "Levantar Zona 0/1 y verificar tráfico base FC 03 en Wireshark (:3000)", "bash scripts/switch_zone.sh zona0"),
        ("Doc", "Inventario de activos con taxonomía CCN-STIC-143 (anexo PLC y SCADA)", "Crear docs/inventario-activos-zona0.md"),
        ("Repaso", "Autoevaluación Fase 1 (Semana 1) + registro de dudas", "Actualizar progreso en agente"),
    ]),
    ("Fase 1: Zonas, Conductos y Riesgos (62443-3-2)", [
        ("Teoría", "62443-3-2: Los 7 pasos para particionar en Zonas y Conductos", "NIST SP 800-82 Rev. 3 (cap. 5)"),
        ("Teoría", "ZCR (Zone & Conduit Risk Assessment) y asignación de SL-T", "Relacionar con Purdue Niveles 0-3.5"),
        ("Lab", "Mapear en FUXA (:1881) el conducto hacia z0-plc-proceso (.10)", "Verificar sondeo solo FC 03"),
        ("Doc", "Dibujar diagrama Zonas/Conductos de zona0-analisis y purdue-live-twin", "Añadir en docs/"),
        ("Repaso", "Simulacro verbal (en español e inglés): explicar qué es una Zona y un Conducto", "5 min sin apuntes"),
    ]),
    ("Fase 2: 62443-3-3 (FR1, FR2, FR3)", [
        ("Teoría", "FR1 (IAC) y FR2 (Control de Uso) en sistemas sin autenticación nativa", "NIST SP 800-82 (control de acceso)"),
        ("Teoría", "FR3 (Integridad del Sistema): validación de entradas y firmware", "Comparar FC 06 legítimo vs 185 °C"),
        ("Lab", "Atacar con Defensa Activa OFF y capturar FC 06 en Wireshark (:3000)", "http://localhost:8080"),
        ("Lab", "Activar Defensa Activa ON y capturar Excepción 0x86 / 0x88", "Validar rechazo DPI L7"),
        ("Doc", "Documentar evidencias FR1–FR3 en docs/matriz-cumplimiento-iec62443.md", "Incluir capturas hexadecimales"),
    ]),
    ("Fase 2: 62443-3-3 (FR4, FR5, FR6, FR7)", [
        ("Teoría", "FR4 (Confidencialidad): Modbus texto plano vs OPC UA Basic256Sha256", "Revisar tramas HELF / ERRF"),
        ("Teoría", "FR5 (Flujo Restringido) y FR6 (Respuesta a Eventos): NDR/IDS en OT", "CCN-STIC-890 (perfil IT/OT)"),
        ("Teoría", "FR7 (Disponibilidad): DoS, backups y resiliencia en planta", "Estudiar IEC/TR 62443-2-3 (parches)"),
        ("Lab", "Revisar alertas de Suricata en EveBox (:5636) tras piloto automático", "Filtrar MITRE T0855 / T0816 / T0846"),
        ("Doc", "Completar los 7 FR en docs/matriz-cumplimiento-iec62443.md", "Subir cambios a GitHub"),
    ]),
    ("Fase 3: Purdue, IDMZ, NIS2 y CRA", [
        ("Teoría", "Arquitectura IDMZ (Nivel 3.5) y Acceso Remoto Seguro (SRA / Jump Host)", "Revisar reglas de firewall L4/L7"),
        ("Teoría", "Directiva NIS2 (Art. 20/21 y plazos 24h / 72h / 1 mes) vs Ley PIC", "Resumir impacto en empresa privada"),
        ("Teoría", "Reglamento Europeo de Ciberresiliencia (CRA) y plataforma SRP", "Guía INCIBE-CERT CRA (nov 2026)"),
        ("Teoría", "SBOM en entornos industriales y gestión de vulnerabilidades (TVM)", "Estudio INCIBE-CERT SBOM (abr 2026)"),
        ("Doc", "Redactar SOP de Hardening y TVM (1 página en español + resumen en inglés)", "docs/sop-hardening-y-tvm-ot.md"),
    ]),
    ("Fase 4: MITRE ATT&CK ICS, Caldera OT y Empleo", [
        ("Teoría", "Estudio INCIBE-CERT: Uso de la herramienta Caldera OT", "Mapear técnicas T0846, T0855, T0888"),
        ("Teoría", "Estudio INCIBE-CERT: Infraestructuras Cloud en SCI (puente con AWS)", "Conectar Nivel 3.5 con analítica cloud"),
        ("Lab", "Generar informe técnico completo desde la consola web (:8080)", "Revisar docs/informe_auditoria_*.md"),
        ("Carrera", "Optimizar CV y LinkedIn con palabras clave OT y enlace a GitHub", "Foco: remoto privado España/Europa"),
        ("Carrera", "Simulacro de entrevista técnica (español + inglés): IEC 62443 + Lab", "Practicar caso práctico de Zona 0/1"),
    ]),
]


def generar_calendario(start_date: dt.date, hour: int = 18):
    """Genera sesiones de lunes a viernes repitiendo los 6 bloques en un ciclo de 12 semanas (60 dias habiles)."""
    sesiones = []
    cur = start_date
    idx = 1
    # Repetimos los 6 bloques 2 veces para cubrir 12 semanas intensivas (60 sesiones)
    for vuelta in (1, 2):
        for fase, dias in FASE_PLAN:
            for tipo, titulo, accion in dias:
                while cur.weekday() >= 5:  # Saltar sabado (5) y domingo (6)
                    cur += dt.timedelta(days=1)
                sesiones.append({
                    "id": idx,
                    "fecha": cur.isoformat(),
                    "hora": f"{hour:02d}:00",
                    "fase": fase if vuelta == 1 else f"{fase} (Profundización)",
                    "tipo": tipo,
                    "titulo": titulo,
                    "accion": accion,
                    "completada": False,
                })
                idx += 1
                cur += dt.timedelta(days=1)
    return sesiones


def cargar_estado():
    if not os.path.exists(STATE_FILE):
        return None
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def guardar_estado(data):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def exportar_ics(sesiones):
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//CarlosOT//Agente Formacion OT ICS//ES",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]
    for s in sesiones:
        d = dt.date.fromisoformat(s["fecha"])
        h = int(s["hora"].split(":")[0])
        dt_start = dt.datetime(d.year, d.month, d.day, h, 0, 0).strftime("%Y%m%dT%H%M%S")
        dt_end = dt.datetime(d.year, d.month, d.day, h + 1, 0, 0).strftime("%Y%m%dT%H%M%S")
        uid = f"ot-plan-{s['id']:03d}@lab-ciber-ot.local"
        desc = f"Fase: {s['fase']}\\nTipo: {s['tipo']}\\nAccion: {s['accion']}"
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTART:{dt_start}",
            f"DTEND:{dt_end}",
            f"SUMMARY:[OT #{s['id']:02d} - {s['tipo']}] {s['titulo']}",
            f"DESCRIPTION:{desc}",
            "END:VEVENT",
        ])
    lines.append("END:VCALENDAR")
    with open(ICS_FILE, "w", encoding="utf-8", newline="\r\n") as f:
        f.write("\n".join(lines) + "\n")


def cmd_init(args):
    start = dt.date.fromisoformat(args.inicio) if args.inicio else dt.date.today()
    sesiones = generar_calendario(start, args.hora)
    guardar_estado({"inicio": start.isoformat(), "hora": args.hora, "sesiones": sesiones})
    exportar_ics(sesiones)
    print(f"[OK] Plan generado: {len(sesiones)} sesiones desde {start.isoformat()} ({args.hora:02d}:00).")
    print(f"[OK] Estado guardado en: {STATE_FILE}")
    print(f"[OK] Calendario exportado a: {ICS_FILE} (importable en Google Calendar)")


def cmd_hoy(_args):
    data = cargar_estado()
    if not data:
        print("Aun no hay plan. Ejecuta: python3 formacion/agente_formacion_ot.py init")
        return
    hoy = dt.date.today().isoformat()
    pendientes = [s for s in data["sesiones"] if not s["completada"]]
    de_hoy = [s for s in data["sesiones"] if s["fecha"] == hoy]
    tarea = de_hoy[0] if de_hoy else (pendientes[0] if pendientes else None)
    if not tarea:
        print("[COMPLETADO] Has finalizado todas las sesiones del plan.")
        return
    done = sum(1 for s in data["sesiones"] if s["completada"])
    total = len(data["sesiones"])
    pct = (done / total) * 100
    print(f"\n=== SESIÓN #{tarea['id']:02d} ({tarea['fecha']} {tarea['hora']}) ===")
    print(f"Fase:      {tarea['fase']}")
    print(f"Tipo:      {tarea['tipo']}")
    print(f"Objetivo:  {tarea['titulo']}")
    print(f"Acción:    {tarea['accion']}")
    print(f"Estado:    {'COMPLETADA' if tarea['completada'] else 'PENDIENTE'}")
    print(f"Progreso:  {done}/{total} ({pct:.1f}%)")
    print(f"Marcar OK: python3 formacion/agente_formacion_ot.py done {tarea['id']}\n")


def cmd_done(args):
    data = cargar_estado()
    if not data:
        print("Primero ejecuta init.")
        return
    for s in data["sesiones"]:
        if s["id"] == args.id:
            s["completada"] = True
            guardar_estado(data)
            print(f"[OK] Sesión #{s['id']:02d} marcada como completada: {s['titulo']}")
            return
    print(f"No se encontró la sesión #{args.id}.")


def cmd_semana(_args):
    data = cargar_estado()
    if not data:
        print("Primero ejecuta init.")
        return
    pendientes = [s for s in data["sesiones"] if not s["completada"]][:5]
    print("\n=== PRÓXIMAS 5 SESIONES PENDIENTES ===")
    for s in pendientes:
        print(f"#{s['id']:02d} | {s['fecha']} {s['hora']} | [{s['tipo']}] {s['titulo']}")
    print()


def main():
    p = argparse.ArgumentParser(description="Agente de formación continua OT/ICS")
    sub = p.add_subparsers(dest="cmd")

    p_init = sub.add_parser("init", help="Inicializa el plan y genera plan_formacion_ot.ics")
    p_init.add_argument("--inicio", help="Fecha YYYY-MM-DD (por defecto hoy)")
    p_init.add_argument("--hora", type=int, default=18, help="Hora diaria (por defecto 18)")
    p_init.set_defaults(func=cmd_init)

    p_hoy = sub.add_parser("hoy", help="Muestra la actividad de hoy o la siguiente pendiente")
    p_hoy.set_defaults(func=cmd_hoy)

    p_done = sub.add_parser("done", help="Marca una sesión como completada")
    p_done.add_argument("id", type=int, help="Número de sesión")
    p_done.set_defaults(func=cmd_done)

    p_sem = sub.add_parser("semana", help="Muestra las próximas 5 sesiones")
    p_sem.set_defaults(func=cmd_semana)

    args = p.parse_args()
    if not args.cmd:
        cmd_hoy(args)
    else:
        args.func(args)


if __name__ == "__main__":
    main()
