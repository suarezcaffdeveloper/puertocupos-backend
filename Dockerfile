# Usamos una imagen oficial de Python ligera
FROM python:3.11-slim

# Evita que Python escriba archivos .pyc en el disco y asegura que los logs salgan directo a la consola
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Establecemos el directorio de trabajo dentro del contenedor
WORKDIR /app

# Instalamos las dependencias del sistema necesarias para compilar ciertas librerías de Postgres
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copiamos e instalamos los requerimientos de Python
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copiamos el resto del código fuente del proyecto
COPY . /app/

# Exponemos el puerto donde correrá FastAPI
EXPOSE 8000

# Comando para arrancar la aplicación usando Uvicorn (servidor ASGI asíncrono)
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]