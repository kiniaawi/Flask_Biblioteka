FROM python:3.10-slim

# Zainstaluj niezbędne narzędzia systemowe
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    libpq-dev \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Najpierw skopiuj requirements.txt i zainstaluj zależności
COPY requirements.txt .
RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# Następnie skopiuj resztę aplikacji
COPY . .

EXPOSE 5000

# Uruchom aplikację
CMD ["python", "app.py"]