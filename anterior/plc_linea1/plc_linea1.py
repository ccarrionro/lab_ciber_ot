import asyncio
from pymodbus.datastore import (
    ModbusDeviceContext,
    ModbusSequentialDataBlock,
    ModbusServerContext,
)
from pymodbus.server import StartAsyncTcpServer


async def main() -> None:
    device = ModbusDeviceContext(
        di=ModbusSequentialDataBlock(1, [0] * 20),
        co=ModbusSequentialDataBlock(1, [1] + [0] * 19),
        hr=ModbusSequentialDataBlock(1, [25, 4, 120, 1450, 100] + [0] * 15),
        ir=ModbusSequentialDataBlock(1, [0] * 20),
    )
    context = ModbusServerContext(devices={1: device}, single=False)
    await StartAsyncTcpServer(context=context, address=("0.0.0.0", 502))


if __name__ == "__main__":
    asyncio.run(main())
