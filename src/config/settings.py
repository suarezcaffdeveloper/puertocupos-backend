from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "PuertoCupos API"
    VERSION: str = "1.0.0"
    
    DATABASE_URL: str
    REDIS_URL: str

    # Esta línea le dice a Pydantic v2 que busque un archivo .env en la raíz
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)

# Instancia global para importar en el proyecto
settings = Settings()