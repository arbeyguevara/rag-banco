"""
Interfaz Streamlit del asistente RAG de BBVA Colombia.
Chat conversacional con historial persistente, panel de analítica y
estética corporativa BBVA.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import uuid
import streamlit as st

from src.rag.pipeline import RAGPipeline
from src.analytics.metrics import ConversationAnalytics

# ── Configuración de página ──
st.set_page_config(
    page_title="Asistente Virtual BBVA Colombia",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Colores corporativos BBVA ──
BBVA_AZUL = "#004481"
BBVA_AZUL_CLARO = "#1464A5"
BBVA_ACENTO = "#2DCCCD"
BBVA_AMARILLO = "#F8CD51"

# ── Estilos personalizados ──
st.markdown(f"""
<style>
    /* Tipografía global */
    html, body, [class*="css"] {{
        font-family: 'Helvetica Neue', 'Segoe UI', Arial, sans-serif;
    }}

    /* Header BBVA */
    .bbva-header {{
        background: linear-gradient(135deg, {BBVA_AZUL} 0%, {BBVA_AZUL_CLARO} 100%);
        padding: 1.8rem 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 12px rgba(0, 68, 129, 0.25);
    }}
    .bbva-header h1 {{
        color: white;
        margin: 0;
        font-size: 2rem;
        font-weight: 700;
        letter-spacing: -0.5px;
    }}
    .bbva-header p {{
        color: #E1EEFB;
        margin: 0.5rem 0 0 0;
        font-size: 1.05rem;
    }}
    .bbva-logo {{
        display: inline-block;
        background: white;
        color: {BBVA_AZUL};
        font-weight: 900;
        font-size: 1.4rem;
        padding: 0.35rem 0.9rem;
        border-radius: 6px;
        margin-right: 1rem;
        letter-spacing: 1px;
    }}

    /* Botones */
    .stButton > button {{
        background-color: {BBVA_AZUL};
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.5rem 1.2rem;
        transition: all 0.2s ease;
    }}
    .stButton > button:hover {{
        background-color: {BBVA_AZUL_CLARO};
        transform: translateY(-1px);
        box-shadow: 0 4px 8px rgba(0, 68, 129, 0.2);
    }}

    /* Mensajes del chat */
    [data-testid="stChatMessage"] {{
        background: rgba(0, 68, 129, 0.08);
        border-radius: 12px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.75rem;
        border: 1px solid rgba(0, 68, 129, 0.2);
    }}
    [data-testid="stChatMessage"] p,
    [data-testid="stChatMessage"] li,
    [data-testid="stChatMessage"] span {{
        color: inherit !important;
    }}

    /* Fuentes (expander) */
    [data-testid="stExpander"] summary {{
        color: {BBVA_ACENTO};
        font-weight: 600;
    }}

    /* Divisor amarillo BBVA */
    hr {{
        border-color: {BBVA_AMARILLO} !important;
        border-width: 2px !important;
        opacity: 0.6;
    }}

    /* Tags de temas frecuentes */
    .tema-tag {{
        display: inline-block;
        background: {BBVA_AZUL};
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.85rem;
        margin: 0.25rem 0.25rem 0.25rem 0;
        white-space: nowrap;
    }}
    .tema-count {{
        background: {BBVA_AMARILLO};
        color: {BBVA_AZUL};
        padding: 0.1rem 0.45rem;
        border-radius: 10px;
        margin-left: 0.4rem;
        font-weight: 700;
        font-size: 0.75rem;
    }}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def cargar_pipeline():
    return RAGPipeline()


def mostrar_fuentes(fuentes: dict):
    """Muestra las fuentes como links reales. Filtra las que no tienen URL válida."""
    if not fuentes:
        return
    validas = {
        n: u for n, u in fuentes.items()
        if u and u.startswith("https://www.bbva.com.co/")
        and ".pag-" not in u and u.endswith(".html")
    }
    if not validas:
        return
    with st.expander(f"📄 Fuentes consultadas ({len(validas)})"):
        for _, url in validas.items():
            st.markdown(f"🔗 [{url}]({url})")


rag = cargar_pipeline()
analytics = ConversationAnalytics()

if "sesion_id" not in st.session_state:
    st.session_state.sesion_id = str(uuid.uuid4())[:8]
if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

# ── Header corporativo ──
st.markdown(f"""
<div class="bbva-header">
    <h1><span class="bbva-logo">BBVA</span>Asistente Virtual · Colombia</h1>
    <p>Resuelve tus dudas sobre cuentas, tarjetas, créditos, inversiones, seguros y servicios digitales.</p>
</div>
""", unsafe_allow_html=True)

# ── Barra lateral con analítica ──
with st.sidebar:
    st.markdown(f"### 📊 Panel de Analítica")

    st.markdown("#### Uso del asistente")
    resumen = analytics.resumen()
    st.metric("Interacciones", resumen["total_interacciones"])
    st.metric("Sesiones", resumen["total_sesiones"])

    if resumen["total_interacciones"] > 0:
        pct = round(100 * resumen["preguntas_dentro_dominio"] /
                    resumen["total_interacciones"])
        st.metric("Preguntas en dominio BBVA", f"{pct}%")

    st.markdown("#### Calidad del sistema")
    calidad = analytics.metricas_calidad()
    if not calidad.get("sin_datos"):
        st.metric("Latencia media", f"{calidad['latencia_promedio_seg']}s")
        st.metric("Score reranker", calidad["score_promedio_reranker"])

    st.markdown("#### Temas frecuentes")
    tags_html = ""
    for palabra, veces in analytics.preguntas_frecuentes(top=8):
        tags_html += (
            f'<span class="tema-tag">{palabra}'
            f'<span class="tema-count">{veces}</span></span> '
        )
    if tags_html:
        st.markdown(tags_html, unsafe_allow_html=True)
    else:
        st.caption("Aún no hay datos suficientes.")

    st.markdown("---")
    st.caption(f"Sesión actual: `{st.session_state.sesion_id}`")
    if st.button("🔄 Nueva conversación", use_container_width=True):
        st.session_state.sesion_id = str(uuid.uuid4())[:8]
        st.session_state.mensajes = []
        st.rerun()

    st.markdown("---")
    st.caption("💙 BBVA Colombia · Asistente RAG")

# ── Historial de la conversación actual ──
for msg in st.session_state.mensajes:
    avatar = "🧑" if msg["role"] == "user" else "🏦"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])
        mostrar_fuentes(msg.get("fuentes", {}))

# ── Entrada del usuario ──
if pregunta := st.chat_input("Escribe tu pregunta sobre productos y servicios de BBVA..."):
    st.session_state.mensajes.append({"role": "user", "content": pregunta})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(pregunta)

    with st.chat_message("assistant", avatar="🏦"):
        with st.spinner("Consultando información de BBVA Colombia..."):
            resultado = rag.responder(pregunta, st.session_state.sesion_id)
        st.markdown(resultado["respuesta"])
        mostrar_fuentes(resultado["fuentes"])

    st.session_state.mensajes.append({
        "role": "assistant",
        "content": resultado["respuesta"],
        "fuentes": resultado["fuentes"],
    })