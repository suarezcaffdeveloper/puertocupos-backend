import asyncio
import sys
from src.database.postgres import async_engine, Base
# Importamos TODOS los modelos de ambos módulos para que SQLAlchemy los registre
from src.modules.terminals.models import Terminal, TerminalCapacity
from src.modules.slots.models import SlotReservation, TruckDetails  # <-- AGREGADOS NUEVOS


async def create_tables():
    print("⏳ Iniciando la creación de tablas en la base de datos...")
    try:
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print("✅ ¡Todas las tablas (Terminales y Slots) fueron procesadas con éxito!")
    except Exception as e:
        print(f"❌ Error al intentar crear las tablas: {e}", file=sys.stderr)
    finally:
        await async_engine.dispose()


if __name__ == "__main__":
    asyncio.run(create_tables())