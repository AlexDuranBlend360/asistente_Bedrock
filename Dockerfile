# ============================================================
# Imagen base: Python 3.11 en versión slim (ligera)
# ============================================================
FROM python:3.11-slim

# ============================================================
# Establecer directorio de trabajo dentro del contenedor
# ============================================================
WORKDIR /app

# ============================================================
# Copiar SOLO el archivo de dependencias primero
# ¿Por qué? Docker cachea las capas. Si requirements.txt 
# no cambia, no reinstala las dependencias cada vez que 
# modifiques app.py. Esto ACELERA los builds.
# ============================================================
COPY requirements.txt .

# Instalar dependencias
RUN pip install --no-cache-dir -r requirements.txt

# ============================================================
# Ahora sí copiar el resto del código
# ============================================================
COPY . .

# ============================================================
# Exponer el puerto que usa Streamlit (8501 por defecto)
# ============================================================
EXPOSE 8501

# ============================================================
# Healthcheck para verificar que la app está corriendo
# ============================================================
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# ============================================================
# Comando para ejecutar la aplicación
# --server.address=0.0.0.0 permite conexiones desde fuera 
#   del contenedor
# --server.port=8501 puerto explícito
# --browser.gatherUsageStats=false no enviar telemetría
# ============================================================
ENTRYPOINT ["streamlit", "run", "app.py", \
    "--server.address=0.0.0.0", \
    "--server.port=8501", \
    "--browser.gatherUsageStats=false"]