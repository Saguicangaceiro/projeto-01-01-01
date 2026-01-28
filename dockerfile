FROM python:3.11-slim

WORKDIR /app

# 1. Instalar dependências do sistema (Node.js é necessário para o frontend do Reflex)
RUN apt-get update && apt-get install -y \
    nodejs \
    npm \
    git \
    unzip \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 2. Instalar dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 3. Copiar o projeto
COPY . .

# 4. Inicializar o Reflex (cria a pasta .web com o frontend React)
RUN reflex init

# 5. Expor portas (3000 = Site, 8000 = API Python)
EXPOSE 3000 8000

# 6. Comando de execução
# --env dev: Modo desenvolvimento (mais lento, mas com hot-reload)
# --backend-host 0.0.0.0: Permite conexão externa no Docker
CMD ["reflex", "run", "--env", "dev", "--backend-host", "0.0.0.0"]