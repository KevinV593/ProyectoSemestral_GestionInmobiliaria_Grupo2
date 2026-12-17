# Imagen del servicio "web": Django 5.2 con su servidor propio (runserver).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TZ=America/Guayaquil

WORKDIR /app

# Primero las dependencias, para que Docker las reutilice si solo cambia el código.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000

# docker-compose.yml reemplaza este comando para aplicar las migraciones antes de arrancar.
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
