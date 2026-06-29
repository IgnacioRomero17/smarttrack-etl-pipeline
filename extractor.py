import requests
import psycopg2
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone, timedelta
import time
import sys
import os


# CONFIGURACIÓN DEL CORREO
REMITENTE_EMAIL = os.environ.get("REMITENTE_EMAIL", "user@gmail.com")
REMITENTE_PASSWORD = os.environ.get("REMITENTE_PASSWORD")
DESTINATARIO_EMAIL = os.environ.get("DESTINATARIO_EMAIL", "user@gmail.com")

# MOTOR DE ALERTAS (Envío de Mail)
def enviar_alerta_email(titulo_prod, precio_viejo, precio_nuevo):
    print(f"📩 Preparando envío de alerta por mail para: {titulo_prod}...")
    
    msg = MIMEMultipart()
    msg['From'] = REMITENTE_EMAIL
    msg['To'] = DESTINATARIO_EMAIL
    msg['Subject'] = f"🚨 ¡ALERTA DE DESCUENTO! - {titulo_prod}"
    
    cuerpo = f"""
    ¡Hola! El sistema SmartTrack detectó una oportunidad de compra:
    
    📱 Producto: {titulo_prod}
    📉 Precio Promedio Histórico: ${precio_viejo:.2f}
    🔥 Precio Actual de Oferta: ${precio_nuevo:.2f}
    
    ¡Revisá el sistema para más detalles!
    """
    msg.attach(MIMEText(cuerpo, 'plain'))
    
    try:
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(REMITENTE_EMAIL, REMITENTE_PASSWORD)
        server.sendmail(REMITENTE_EMAIL, DESTINATARIO_EMAIL, msg.as_string())
        server.quit()
        print(f"📧 ¡Mail enviado con éxito para {titulo_prod}!")
    except Exception as e:
        print(f"❌ No se pudo enviar el mail: {e}")

# EXTRACCIÓN (ET) con Timeout Antibloqueos
def extraer_smartphones_mock():
    url = "https://dummyjson.com/products/category/smartphones"
    try:
        # Agregamos timeout=30 para evitar que internet se quede colgado eternamente
        response = requests.get(url, timeout=30)
        if response.status_code != 200:
            return []
        data = response.json()
        resultados = data.get("products", [])
        productos = []
        
        hora_vuelta = datetime.now(timezone.utc) - timedelta(hours=3)
        
        for item in resultados:
            try:
                productos.append({
                    "titulo": item.get("title", "Sin título"),
                    "marca": item.get("brand", "Genérica"),
                    "url": f"https://mitienda.com/producto/{item.get('id')}",
                    "precio": float(item.get("price", 0.0)),
                    "fecha_extraccion": hora_vuelta
                })
            except:
                continue
        return productos
    except Exception as e:
        print(f"❌ Falló la conexión con la API externa: {e}")
        return []

# CARGA E INTELIGENCIA DE PRECIOS (L + Analytics)
def guardar_y_analizar_precios(lista_productos):
    conexion_config = {
        "host": "postgres_db", "port": "5432", "user": "admin", "password": "admin", "database": "smarttrack"
    }
    
    try:
        conn = psycopg2.connect(**conexion_config)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dim_productos (
                id_producto SERIAL PRIMARY KEY, titulo VARCHAR(255) UNIQUE, marca VARCHAR(100), url TEXT
            );
            CREATE TABLE IF NOT EXISTS fact_historial_precios (
                id_precio SERIAL PRIMARY KEY, id_producto INT REFERENCES dim_productos(id_producto), precio NUMERIC(10, 2), fecha_extraccion TIMESTAMP
            );
        """)
        conn.commit()
        
        for prod in lista_productos:
            cursor.execute("""
                INSERT INTO dim_productos (titulo, marca, url) VALUES (%s, %s, %s) ON CONFLICT (titulo) DO NOTHING;
            """, (prod['titulo'], prod['marca'], prod['url']))
            
            cursor.execute("SELECT id_producto FROM dim_productos WHERE titulo = %s;", (prod['titulo'],))
            id_producto = cursor.fetchone()[0]
            
            cursor.execute("""
                SELECT AVG(precio) FROM fact_historial_precios WHERE id_producto = %s;
            """, (id_producto,))
            resultado_promedio = cursor.fetchone()[0]
            
            if resultado_promedio is not None:
                promedio_historico = float(resultado_promedio)
                precio_actual = prod['precio']
                
                if precio_actual < (promedio_historico * 0.95):
                    print(f"\n🎯 ¡OFERTA DETECTADA para {prod['titulo']}!")
                    print(f"Histórico: ${promedio_historico:.2f} -> Actual: ${precio_actual:.2f}")
                    enviar_alerta_email(prod['titulo'], promedio_historico, precio_actual)
            
            cursor.execute("""
                INSERT INTO fact_historial_precios (id_producto, precio, fecha_extraccion) VALUES (%s, %s, %s);
            """, (id_producto, prod['precio'], prod['fecha_extraccion']))
            
        conn.commit()
        print("✅ Procesamiento e inserción de historial finalizado con éxito.")
        cursor.close()
        conn.close()
        
    except Exception as error:
        print(f"❌ Error en la base de datos: {error}")

# ENTRADA PRINCIPAL (Orquestador Autónomo de Docker)
if __name__ == "__main__":
    print("⏰ [SmartTrack] Pipeline Autónomo Iniciado Correctamente.")
    
    sys.stdout.reconfigure(line_buffering=True)
    
    while True:
        hora_local = datetime.now(timezone.utc) - timedelta(hours=3)
        print(f"\n🚀 [{hora_local.strftime('%H:%M:%S')}] Iniciando ciclo automático de extracción...")
        smartphones = extraer_smartphones_mock()
        if smartphones:
            guardar_y_analizar_precios(smartphones)
            
        print("💤 Tarea finalizada con éxito. Durmiendo por 5 minutos...")
        time.sleep(300) # Duerme 5 minutos clavados antes de la próxima consulta a la API