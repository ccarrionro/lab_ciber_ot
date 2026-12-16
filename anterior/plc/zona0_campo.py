#!/usr/bin/env python3
"""
Simulador de sensores y motores de Zona 0 (Nivel 0 Purdue).
Se comunica por Modbus TCP con plc-linea1 (10.10.10.10:502, Unit ID 1):
- Lee coils CO0 (motor principal) y CO1 (bomba refrigeración) y registros HR0..HR4.
- Simula dinámica térmica, presión, caudal, RPM, sensor inductivo (CO2),
  contador de piezas (HR4) y alarma de sobretemperatura (CO3 si HR0 >= 85).
"""

import logging
import random
import time
from pymodbus.client import ModbusTcpClient

PLC_HOST = "10.10.10.10"
PLC_PORT = 502
UNIT_ID = 1
POLL_SECONDS = 2.0

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [ZONA0] %(levelname)s: %(message)s",
)
logger = logging.getLogger("zona0_campo")


def bucle_zona0() -> None:
    temp = 25
    presion = 4
    caudal = 120
    piezas = 100

    logger.info("Iniciando simulador de Zona 0 hacia %s:%s (Unit ID %s)", PLC_HOST, PLC_PORT, UNIT_ID)

    while True:
        client = ModbusTcpClient(PLC_HOST, port=PLC_PORT, timeout=2)
        try:
            if client.connect():
                rr_co = client.read_coils(address=0, count=4, device_id=UNIT_ID)
                rr_hr = client.read_holding_registers(address=0, count=5, device_id=UNIT_ID)

                if not rr_co.isError() and not rr_hr.isError():
                    co = list(rr_co.bits[:4])
                    hr = list(rr_hr.registers[:5])

                    # Respeta consignas manuales bruscas en HR0 (por ejemplo desde la HMI)
                    if abs(int(hr[0]) - temp) > 3:
                        temp = int(hr[0])

                    # Mantiene el contador de piezas si se modificó externamente hacia arriba
                    if int(hr[4]) > piezas:
                        piezas = int(hr[4])

                    motor_on = bool(co[0])
                    bomba_on = bool(co[1])

                    # Evolución de temperatura en Zona 0
                    if motor_on and not bomba_on:
                        temp = min(110, temp + random.choice([0, 1, 2]))
                    elif bomba_on:
                        temp = max(20, temp - random.choice([1, 2, 3]))
                    else:
                        temp = max(20, min(110, temp + random.choice([-1, 0])))

                    # Evolución de presión, caudal, RPM e inductivo de pieza
                    if motor_on:
                        presion = max(1, min(10, presion + random.choice([-1, 0, 1])))
                        caudal = max(40, min(250, 120 + random.choice([-15, -5, 0, 5, 15])))
                        rpm = 1450 + random.choice([-15, 0, 15])
                        inductivo = 1 if random.random() < 0.45 else 0
                        if inductivo == 1:
                            piezas += 1
                    else:
                        presion = max(1, min(10, presion + random.choice([-1, 0])))
                        caudal = 0
                        rpm = 0
                        inductivo = 0

                    alarma = 1 if temp >= 85 else 0

                    # Escribe HR0..HR4 y actualiza CO2..CO3 en el PLC
                    client.write_registers(
                        address=0,
                        values=[temp, presion, caudal, rpm, piezas],
                        device_id=UNIT_ID,
                    )
                    client.write_coils(
                        address=2,
                        values=[bool(inductivo), bool(alarma)],
                        device_id=UNIT_ID,
                    )

                    logger.debug(
                        "T=%s°C P=%sbar Q=%sL/m RPM=%s Piezas=%s CO0=%s CO1=%s CO2=%s CO3=%s",
                        temp, presion, caudal, rpm, piezas, int(motor_on), int(bomba_on), inductivo, alarma,
                    )
            else:
                logger.warning("Sin conexión Modbus TCP con %s:%s", PLC_HOST, PLC_PORT)
        except Exception as exc:
            logger.error("Error en ciclo de Zona 0: %s", exc)
        finally:
            client.close()

        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    bucle_zona0()
