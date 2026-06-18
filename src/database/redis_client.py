import redis.asyncio as aioredis
from src.config.settings import settings
import logging

logger = logging.getLogger(__name__)

class RedisClient:
    def __init__(self):
        self.client: aioredis.Redis | None = None

    def connect(self):
        """Inicializa el pool de conexiones al Redis Real de Docker"""
        self.client = aioredis.from_url(
            settings.REDIS_URL, 
            encoding="utf-8", 
            decode_responses=True
            # Quitamos el protocol=2 y quitamos el try/except de fakeredis
        )
        logger.info("Pool de conexiones a Redis Real inicializado con éxito.")

    async def close(self):
        if self.client:
            await self.client.close()
            logger.info("Conexión a Redis cerrada.")

    async def ping(self) -> bool:
        try:
            return await self.client.ping()
        except Exception as e:
            logger.error(f"Error fatal al conectar con Redis Real: {e}")
            return False

redis_client = RedisClient()