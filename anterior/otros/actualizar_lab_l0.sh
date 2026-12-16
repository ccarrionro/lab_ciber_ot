#!/usr/bin/env bash
set -euo pipefail

COMPOSE_FILE="docker-compose.yaml"
PLC_DIR="plc"
PLC_SCRIPT="${PLC_DIR}/plc_linea1.py"

if [ ! -f "$COMPOSE_FILE" ]; then
    echo "[ERROR] No se encontro $COMPOSE_FILE en el directorio actual ($(pwd))."
    echo "        Ejecuta este script desde /mnt/c/tmp/CS_OT/LAB"
    exit 1
fi

# 1. Copia de seguridad del docker-compose.yaml actual
BACKUP_FILE="${COMPOSE_FILE}.bak_$(date +%Y%m%d_%H%M%S)"
cp "$COMPOSE_FILE" "$BACKUP_FILE"
echo "[OK] Copia de seguridad creada: $BACKUP_FILE"

# 2. Crear carpeta plc/ y el simulador de Nivel 0 (sensores, motor, inductivo)
mkdir -p "$PLC_DIR"
cat << 'EOF' > "$PLC_SCRIPT"
import asyncio
import random
from pymodbus.server import StartAsyncTcpServer
from pymodbus.datastore import ModbusSequentialDataBlock, ModbusSlaveContext, ModbusServerContext

# Inicializacion de memoria: Coils (CO0..CO99) y Holding Registers (HR0..HR99)
# CO0=1 arranca el motor encendido por defecto
coils = ModbusSequentialDataBlock(0, [1, 0, 0, 0] + [0] * 96)
hrs = ModbusSequentialDataBlock(0, [25, 0, 0, 0, 0] + [0] * 95)

slave = ModbusSlaveContext(co=coils, hr=hrs, zero_mode=True)
context = ModbusServerContext(slaves=slave, single=True)

async def simulador_proceso_fisico():
    temp = 25.0
    rpm = 0
    piezas = 0
    ciclo = 0

    while True:
        ciclo += 1
        # Leer comandos actuales (pueden ser modificados desde FUXA o un ataque FC 5)
        motor_on = bool(slave.getValues(1, 0, count=1)[0])
        bomba_on = bool(slave.getValues(1, 1, count=1)[0])

        # 1. Dinamica del motor (rampa de aceleracion/frenado)
        if motor_on:
            rpm = min(1500, rpm + 250)
        else:
            rpm = max(0, rpm - 300)

        # 2. Sensor inductivo (detecta pieza metalica cada 3 segundos si la cinta se mueve)
        if rpm >= 500 and (ciclo % 3 == 0):
            inductivo = 1
            piezas += 1
        else:
            inductivo = 0

        # 3. Dinamica termica (calentamiento por motor, enfriamiento por bomba)
        if motor_on:
            temp += 2.5 if not bomba_on else -1.8
        else:
            temp -= 1.2
        temp = max(20.0, min(95.0, temp + random.uniform(-0.3, 0.3)))

        # 4. Logica automatica del PLC (termostato bomba y alarma)
        if temp >= 60.0 and not bomba_on:
            bomba_on = True
            slave.setValues(1, 1, [1])
        elif temp <= 40.0 and bomba_on:
            bomba_on = False
            slave.setValues(1, 1, [0])

        alarma_temp = 1 if temp >= 75.0 else 0

        # 5. Sensores de presion (bar x10) y caudal (L/min)
        presion = int((rpm / 1500.0) * 45 + (15 if bomba_on else 0) + random.randint(-1, 1))
        presion = max(0, presion)
        caudal = int((rpm / 1500.0) * 110 + random.randint(-2, 2)) if rpm > 0 else 0
        caudal = max(0, caudal)

        # Escribir valores actualizados en la memoria Modbus del PLC
        slave.setValues(3, 0, [int(round(temp)), presion, caudal, rpm, piezas])
        slave.setValues(1, 2, [inductivo, alarma_temp])

        print(
            f"[L0->L1] Motor:{int(motor_on)} ({rpm} RPM) | Temp:{temp:.1f}C | "
            f"Pres:{presion/10:.1f}bar | Caudal:{caudal}L/m | Bomba:{int(bomba_on)} | "
            f"Inductivo:{inductivo} (Piezas:{piezas}) | Alarma:{alarma_temp}",
            flush=True,
        )
        await asyncio.sleep(1)

async def main():
    print("PLC-LINEA1 + Simulador Nivel 0 activo en 10.10.10.10:502", flush=True)
    asyncio.create_task(simulador_proceso_fisico())
    await StartAsyncTcpServer(context=context, address=("0.0.0.0", 502))

if __name__ == "__main__":
    asyncio.run(main())
EOF
echo "[OK] Simulador Nivel 0 creado/actualizado en $PLC_SCRIPT"

# 3. Modificar el bloque plc-linea1-l1 en docker-compose.yaml (sin dependencias externas)
python3 - "$COMPOSE_FILE" << 'PYEOF'
import sys

compose_path = sys.argv[1]
with open(compose_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

new_block = [
    "  plc-linea1-l1:\n",
    "    image: python:3.12-slim\n",
    "    container_name: plc-linea1-l1\n",
    "    hostname: plc-linea1-l1\n",
    "    volumes:\n",
    "      - ./plc:/app\n",
    "    command: >\n",
    '      sh -c "pip install -q pymodbus==3.6.9 && python3 /app/plc_linea1.py"\n',
    "    networks:\n",
    "      net_l1_plc:\n",
    "        ipv4_address: 10.10.10.10\n",
    "\n",
]

start_idx = None
end_idx = None

for i, line in enumerate(lines):
    if line.strip() == "plc-linea1-l1:" and line.startswith("  ") and not line.startswith("   "):
        start_idx = i
        break

if start_idx is None:
    print("[ERROR] No se encontro el servicio 'plc-linea1-l1:' en docker-compose.yaml.")
    sys.exit(1)

for j in range(start_idx + 1, len(lines)):
    line = lines[j]
    stripped = line.strip()
    if not stripped:
        continue
    indent = len(line) - len(line.lstrip(" "))
    if indent <= 2:
        end_idx = j
        break

if end_idx is None:
    end_idx = len(lines)

updated_lines = lines[:start_idx] + new_block + lines[end_idx:]

with open(compose_path, "w", encoding="utf-8", newline="\n") as f:
    f.writelines(updated_lines)

print("[OK] Bloque 'plc-linea1-l1' actualizado en docker-compose.yaml.")
PYEOF

# 4. Validar sintaxis YAML con Docker Compose
echo "[INFO] Validando sintaxis de $COMPOSE_FILE..."
if docker compose config -q; then
    echo "[OK] Sintaxis YAML valida."
else
    echo "[ERROR] La validacion YAML fallo. Restaurando copia de seguridad..."
    cp "$BACKUP_FILE" "$COMPOSE_FILE"
    exit 1
fi

# 5. Aplicar cambios recreando solo plc-linea1-l1
echo "[INFO] Recreando contenedor plc-linea1-l1..."
docker compose up -d --force-recreate plc-linea1-l1

echo ""
echo "=========================================================="
echo " Actualizacion completada con exito."
echo " Para ver los sensores y el motor en tiempo real ejecuta:"
echo "   docker logs -f plc-linea1-l1"
echo "=========================================================="
