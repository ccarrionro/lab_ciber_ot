import os
import time
from pymodbus.client import ModbusTcpClient

PLC_HOST = os.getenv("PLC_HOST", "10.10.10.11")
PLC_PORT = int(os.getenv("PLC_PORT", "502"))


def main():
    while True:
        client = ModbusTcpClient(PLC_HOST, port=PLC_PORT, timeout=2)
        if client.connect():
            co = client.read_coils(0, count=4, slave=1)
            if not co.isError():
                m101 = "MARCHA" if co.bits[0] else "PARO"
                xv104 = "ABIERTA" if co.bits[1] else "CERRADA"
                al105 = "ACTIVA" if co.bits[2] else "NORMAL"
                estop = "ON" if co.bits[3] else "OFF"
                vel_feedback = 75 if co.bits[0] and not co.bits[3] else 0
                client.write_register(3, vel_feedback, slave=1)
                print(f"[Z0-ACTUADORES] M101={m101} ({vel_feedback}%) | XV104={xv104} | AL105={al105} | ESTOP={estop}")
            client.close()
        else:
            print(f"[Z0-ACTUADORES] Esperando PLC en {PLC_HOST}:{PLC_PORT}...")
        time.sleep(2)


if __name__ == "__main__":
    main()
