#!/usr/bin/env python3
import asyncio
import inspect
from pymodbus.datastore import (
    ModbusSequentialDataBlock,
    ModbusServerContext,
)

try:
    from pymodbus.datastore import ModbusDeviceContext as SlaveOrDeviceContext
except ImportError:
    from pymodbus.datastore import ModbusSlaveContext as SlaveOrDeviceContext

from pymodbus.server import StartAsyncTcpServer


def build_context() -> ModbusServerContext:
    block_kwargs = {"zero_mode": True} if "zero_mode" in inspect.signature(ModbusSequentialDataBlock.__init__).parameters else {}
    store = SlaveOrDeviceContext(
        di=ModbusSequentialDataBlock(0, [0] * 20, **block_kwargs) if block_kwargs else ModbusSequentialDataBlock(1, [0] * 20),
        co=ModbusSequentialDataBlock(0, [1, 0, 0, 0] + [0] * 16, **block_kwargs) if block_kwargs else ModbusSequentialDataBlock(1, [1, 0, 0, 0] + [0] * 16),
        hr=ModbusSequentialDataBlock(0, [25, 4, 120, 1450, 100] + [0] * 15, **block_kwargs) if block_kwargs else ModbusSequentialDataBlock(1, [25, 4, 120, 1450, 100] + [0] * 15),
        ir=ModbusSequentialDataBlock(0, [0] * 20, **block_kwargs) if block_kwargs else ModbusSequentialDataBlock(1, [0] * 20),
    )

    sig = inspect.signature(ModbusServerContext.__init__).parameters
    if "devices" in sig:
        return ModbusServerContext(devices={1: store}, single=False)
    return ModbusServerContext(slaves={1: store}, single=False)


async def main() -> None:
    context = build_context()
    await StartAsyncTcpServer(context=context, address=("0.0.0.0", 502))


if __name__ == "__main__":
    asyncio.run(main())
