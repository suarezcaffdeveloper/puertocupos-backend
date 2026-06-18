# src/database/postgres.py (o el nombre de tu archivo de base de datos)
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from src.config.settings import settings

# 1. Creamos el motor asíncrono para Postgres
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False, # 💡 CONSEJO EXTRA: Cambia echo a False durante el test de estrés. 
                # Imprimir miles de SQLs por la consola ralentiza una enormidad a Python.
    
    # --- 🏎️ CONFIGURACIÓN DE ALTA CONCURRENCIA ---
    pool_size=20,         # Mantiene hasta 50 conexiones abiertas listas para usar
    max_overflow=30,     # Permite abrir hasta 100 conexiones extra si hay picos de tráfico
    pool_timeout=30       # Espera hasta 30 segundos antes de dar error de timeout
)

# 2. Creamos la fábrica de sesiones
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# 3. La clase Base de la que heredan todos tus modelos de la BD
Base = declarative_base()

# Tu función para inyectar la BD en los endpoints (Depends)
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()