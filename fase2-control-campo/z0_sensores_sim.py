import math
import os
import time
from pymodbus.client import ModbusTcpClient

PLC_HOST = os.getenv("PLC_HOST", "10.10.10.11")
PLC_PORT = int(os.getenv("PLC_PORT", "502"))


def main():
    step = 0
    while True:
        client = ModbusTcpClient(PLC_HOST, port=PLC_PORT, timeout=2)
        if client.connect():
            hr = client.read_holding_registers(0, count=6, slave=1)
            co = client.read_coils(0, count=4, slave=1)
            if not hr.isError() and not co.isError():
                caudal_base = 115 + int(15 * math.sin(step * 0.4))
                motor_on = 1 if co.bits[0] else 0
                valvula_on = 1 if co.bits[1] else 0
                nivel_actual = hr.registers[2]
                delta_nivel = (2 if motor_on else 0) + (1 if valvula_on else 0) - 1
                nuevo_nivel = max(5, min(98, nivel_actual + delta_nivel))
                presion = 22 + (8 if motor_on else 0) + int(2 * math.cos(step * 0.5))
                caudal = caudal_base + (25 if motor_on and valvula_on else 0)
                client.write_registers(0, [caudal, presion, nuevo_nivel], slave=1)
                print(f"[Z0-SENSORES] step={step} FT101={caudal} PT102={presion/10:.1f}bar LT103={nuevo_nivel}% M101={motor_on} XV104={valvula_on}")
            client.close()
        else:
            print(f"[Z0-SENSORES] Esperando PLC en {PLC_HOST}:{PLC_PORT}...")
        step += 1
        time.sleep(2)


if __name__ == "__main__":
    main()
