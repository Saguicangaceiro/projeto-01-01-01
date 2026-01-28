FROM python:3.11-slim

WORKDIR /app

# Instala as dependências
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia todo o código para dentro do container
COPY . .

# Expõe a porta do Streamlit
EXPOSE 8501

# Comando para iniciar o app e verificar se a pasta de dados existe
CMD mkdir -p instance && streamlit run app.py --server.port=8501 --server.address=0.0.0.0