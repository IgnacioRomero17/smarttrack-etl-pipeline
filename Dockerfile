FROM python:3.10-slim

WORKDIR /app

# Copiamos SOLO el extractor y los requisitos
COPY extractor.py requirements.txt /app/

# Instalamos las librerías necesarias
RUN pip install --no-cache-dir -r requirements.txt

# Variable de entorno para ver los logs al instante en la terminal
ENV PYTHONUNBUFFERED=1

# Ejecutamos directamente tu extractor autónomo
CMD ["python", "extractor.py"]