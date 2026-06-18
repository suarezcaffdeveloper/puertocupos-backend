from contextlib import asynccontextmanager
from fastapi import FastAPI

from src.database.postgres import engine, Base
from src.modules.terminals.models import Terminal, TerminalCapacity
from src.modules.slots.models import SlotReservation, TruckDetails
from src.database.redis_client import redis_client
from src.modules.terminals.router import router as terminals_router
from src.modules.slots.router import router as slots_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 Creando tablas en PostgreSQL si no existen...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Tablas sincronizadas con éxito.")

    redis_client.connect()
    await redis_client.ping()
    yield
    await redis_client.close()


app = FastAPI(title="Puerto Cupos API", version="0.1.0", lifespan=lifespan)

app.include_router(terminals_router, prefix="/api/v1")
app.include_router(slots_router, prefix="/api/v1")