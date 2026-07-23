# Imagen base con Python 3.10 + Playwright + Chromium preinstalados.
# El scraper de BBVA requiere navegador real para evadir la proteccion anti-bot.
FROM mcr.microsoft.com/playwright/python:v1.47.0-jammy

WORKDIR /app

# Dependencias primero (aprovecha cache de capas de Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Codigo de la aplicacion
COPY src/ ./src/
COPY app/ ./app/

# Streamlit usa 8501
EXPOSE 8501

# Config para que Streamlit corra sano dentro del contenedor
ENV STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    PYTHONUNBUFFERED=1

CMD ["streamlit", "run", "app/streamlit_app.py"]