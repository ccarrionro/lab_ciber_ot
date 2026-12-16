import asyncio
from pymodbus.datastore import ModbusSequentialDataBlock, ModbusSlaveContext, ModbusServerContext
from pymodbus.server import StartAsyncTcpServer


async def control_loop(context):
    slave = context[0x01]
    # Valores iniciales: HR0=120 caudal, HR1=25 presion (2.5 bar), HR2=55 nivel (%), HR3=0 vel motor
    slave.setValues(3, 0, [120, 25, 55, 0, 80, 0])
    # CO0=0 marcha motor, CO1=1 valvula abierta, CO2=0 alarma nivel, CO3=0 parada segura
    slave.setValues(1, 0, [0, 1, 0, 0])

    while True:
        hr = slave.getValues(3, 0, 6)
        co = slave.getValues(1, 0, 4)
        estop = bool(co[3])
        nivel = hr[2]
        setpoint_nivel = hr[4]

        if estop:
            co[0] = 0
            co[1] = 0
            hr[3] = 0
        else:
            if nivel < setpoint_nivel - 5:
                co[0] = 1
                co[1] = 1
                hr[3] = 75
            elif nivel > setpoint_nivel + 10:
                co[0] = 0
                hr[3] = 0
                co[2] = 1

        if nivel <= 90:
            co[2] = 0

        slave.setValues(3, 0, hr)
        slave.setValues(1, 0, co)
        await asyncio.sleep(2)


async def main():
    store = ModbusSlaveContext(
        di=ModbusSequentialDataBlock(0, [0] * 16),
        co=ModbusSequentialDataBlock(0, [0] * 16),
        hr=ModbusSequentialDataBlock(0, [0] * 16),
        ir=ModbusSequentialDataBlock(0, [0] * 16),
    )
    context = ModbusServerContext(slaves={0x01: store}, single=False)
    asyncio.create_task(control_loop(context))
    await StartAsyncTcpServer(context=context, address=("0.0.0.0", 502))


if __name__ == "__main__":
    asyncio.run(main())
