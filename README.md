# SmartTrack: Automated ETL Pipeline & Price Analytics

SmartTrack es un pipeline de datos (ETL) completamente automatizado y contenedorizado que extrae información de precios de smartphones en tiempo real, procesa los datos bajo un modelo analítico de tipo Estrella y dispara alertas automatizadas por correo electrónico cuando detecta oportunidades de descuento.

## 🏗️ Arquitectura del Sistema

El proyecto está diseñado bajo una arquitectura de microservicios utilizando **Docker Compose**:

* **Extractor (Python 3.10-slim):** Servicio autónomo que consulta una API externa cada 5 minutos, calcula variaciones analíticas y gestiona el motor de alertas.
* **Storage (PostgreSQL 15):** Base de datos relacional que almacena el catálogo de productos y el historial de precios.
* **Frontend (Streamlit):** Interfaz analítica para monitorear la evolución de precios.

## 📊 Modelo de Datos (Estrella)
El almacenamiento está optimizado para Business Intelligence a través de dos tablas principales:
* `dim_productos` (Tabla de Dimensión - Catálogo único de productos con Upsert integrado).
* `fact_historial_precios` (Tabla de Hechos - Historial temporal de precios correlacionado).

## ⚡ Características Principales
* **Orquestación Autónoma:** Bucle de control infinito con manejo de ventanas de tiempo (`time.sleep`) independiente del sistema operativo.
* **Motor de Alertas Inteligente:** Monitorea el promedio histórico de cada producto y gatilla un correo SMTP seguro (SSL) si el precio actual cae más de un 5%.
* **Resiliencia de Red:** Implementación de políticas de `timeout` en peticiones HTTP y manejo seguro de cierres de conexiones a bases de datos.
* **Sincronización de Huso Horario:** Configuración nativa de Docker para operar con la zona horaria local (`America/Argentina/Buenos_Aires`).

## 🛠️ Requisitos Previos
* Docker y Docker Compose instalados.
* Python 3.10 o superior (si se desea ejecutar localmente sin contenedores).