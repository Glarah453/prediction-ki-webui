# FROM python:3.11.9-slim
#
# ENV PYTHONUNBUFFERED=1
#
# RUN apt-get update && apt-get install -y \
#     build-essential \
#     gcc \
#     g++ \
#     libgomp1 \
#     libxrender1 \
#     libxext6 \
#     libx11-6 \
#     openbabel \
#     openjdk-17-jre-headless \
#     wget \
#     unzip \
#     && rm -rf /var/lib/apt/lists/*
#
# WORKDIR /app
#
# COPY requirements.txt .
#
# RUN pip install --upgrade pip
# RUN pip install --no-cache-dir -r requirements.txt
#
# COPY . .
#
# RUN chmod +x ./smina
#
# CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT}



FROM python:3.11.9-slim

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    git \
    libgomp1 \
    libxrender1 \
    libxext6 \
    libx11-6 \
    openjdk-17-jre-headless \
    openbabel \
    libopenbabel-dev \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Directorio de trabajo
WORKDIR /app

# Instalar dependencias Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el proyecto
COPY . .

# Puerto
# EXPOSE 8000
#
# Arrancar
# CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port $PORT"]
