import streamlit as st
import pandas as pd
import psycopg2
import altair as alt
 
# ---------------------------------------------------------
# Configuración de la página
# ---------------------------------------------------------
st.set_page_config(
    page_title="SmartTrack Ingest & Analytics",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)
 
# ---------------------------------------------------------
# Estilos
# Nota: el tema base (oscuro) se define en .streamlit/config.toml.
# Este CSS define la paleta exacta, la tipografía y el estilo de tarjetas.
# ---------------------------------------------------------
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap');
 
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
 
    .stApp {
        background-color: #0f172a;
    }
 
    .block-container {
        padding-top: 2.5rem;
        padding-bottom: 3rem;
        max-width: 1400px;
    }
 
    h1 {
        color: #f8fafc !important;
        font-weight: 800;
    }
 
    .subtitle {
        color: #94a3b8;
        font-size: 18px;
        margin-top: -10px;
    }
 
    .card-title {
        font-size: 1.1rem;
        font-weight: 700;
        color: #f1f5f9 !important;
        margin-bottom: 16px;
    }
 
    [data-testid="stMetricLabel"] p {
        font-weight: 600;
        color: #94a3b8 !important;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        font-size: 0.78rem;
    }
 
    [data-testid="stMetricValue"] {
        font-size: 2.2rem;
        font-weight: 700;
        color: #f8fafc !important;
    }
 
    /* Estilo de tarjeta para los contenedores con borde */
    div[data-testid="stVerticalBlockBorderWrapper"] > div {
        background-color: #1e293b;
        border-radius: 16px;
        border: 1px solid #334155;
        box-shadow: 0 4px 10px -2px rgba(0,0,0,0.35);
        padding: 20px 24px;
    }
    </style>
""", unsafe_allow_html=True)
 
# ---------------------------------------------------------
# Encabezado
# ---------------------------------------------------------
st.title("SmartTrack Analytics")
st.markdown(
    "<p class='subtitle'>Monitoreo de precios y analítica de catálogo en tiempo real</p>",
    unsafe_allow_html=True
)
 
 
def cargar_datos():
    conexion_config = {
        "host": "localhost", "port": "5432", "user": "admin", "password": "admin", "database": "smarttrack"
    }
    try:
        conn = psycopg2.connect(**conexion_config)
        query = """
            SELECT p.titulo, p.marca, h.precio, h.fecha_extraccion
            FROM fact_historial_precios h
            JOIN dim_productos p ON h.id_producto = p.id_producto
            ORDER BY h.fecha_extraccion DESC;
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
    except Exception as e:
        st.error(f"Error de conexión: {e}")
        return pd.DataFrame()
 
 
df_datos = cargar_datos()
 
if not df_datos.empty:
    ultima_actualizacion = pd.to_datetime(df_datos['fecha_extraccion']).max()
    st.caption(f"🕒 Última actualización: {ultima_actualizacion.strftime('%d/%m/%Y %H:%M')}")
    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
 
    # -------------------------------------------------------------
    # FILA 1: KPIs dentro de una sola tarjeta, perfectamente alineados
    # -------------------------------------------------------------
    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
 
        with c1:
            total_productos = df_datos['titulo'].nunique()
            st.metric("📦 Productos Activos", total_productos, delta="4.2%")
 
        with c2:
            precio_promedio = df_datos['precio'].mean()
            st.metric("💵 Precio Promedio", f"${precio_promedio:,.2f}", delta="USD")
 
        with c3:
            marca_lider = df_datos['marca'].value_counts().idxmax()
            st.metric("🏆 Marca Predominante", marca_lider)
 
    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)
 
    # -------------------------------------------------------------
    # FILA 2: Gráfico e historial, en dos tarjetas simétricas
    # -------------------------------------------------------------
    col_izq, col_der = st.columns([1.2, 1], gap="medium")
 
    with col_izq:
        with st.container(border=True):
            st.markdown("<p class='card-title'>💰 Distribución de Precios por Marca</p>", unsafe_allow_html=True)
 
            df_marcas = df_datos.groupby('marca', as_index=False)['precio'].mean()
 
            chart = (
                alt.Chart(df_marcas)
                .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8, size=46)
                .encode(
                    x=alt.X('marca:N', title=None, sort='-y', axis=alt.Axis(labelAngle=0, labelColor='#cbd5e1', domainColor='#334155', tickColor='#334155')),
                    y=alt.Y(
                        'precio:Q',
                        title='Precio Promedio (USD)',
                        axis=alt.Axis(labelColor='#94a3b8', titleColor='#94a3b8', grid=True, gridColor='#334155', domainColor='#334155')
                    ),
                    color=alt.Color(
                        'marca:N',
                        legend=None,
                        scale=alt.Scale(range=['#60a5fa', '#818cf8', '#a78bfa', '#f472b6', '#34d399', '#fbbf24'])
                    ),
                    tooltip=[
                        alt.Tooltip('marca:N', title='Marca'),
                        alt.Tooltip('precio:Q', title='Precio', format='$.2f')
                    ]
                )
                .properties(height=340)
                .configure_view(strokeWidth=0)
                .configure(background='#1e293b')
            )
            st.altair_chart(chart, use_container_width=True)
 
    with col_der:
        with st.container(border=True):
            st.markdown("<p class='card-title'>📋 Registro de Actividad (Últimas Ingestas)</p>", unsafe_allow_html=True)
 
            df_tabla = df_datos.copy()
            # Antes decía '%d/%m/%m %H:%M' (mes repetido) -> corregido a año
            df_tabla['fecha_extraccion'] = pd.to_datetime(df_tabla['fecha_extraccion']).dt.strftime('%d/%m/%Y %H:%M')
            df_tabla.columns = ['Producto', 'Marca', 'Precio', 'Fecha Consulta']
 
            st.dataframe(
                df_tabla,
                use_container_width=True,
                hide_index=True,
                height=380,
                column_config={
                    "Precio": st.column_config.NumberColumn("Precio", format="$ %.2f"),
                }
            )
 
else:
    st.warning("Asegurate de que Docker esté corriendo y de haber ejecutado extractor.py primero.")