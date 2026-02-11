import streamlit as st
import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from gspread_dataframe import get_as_dataframe, set_with_dataframe
import secrets
import unicodedata
import os
import streamlit.components.v1 as components

# 1. CONFIGURACIÓN
st.set_page_config(page_title="TONUCOS Gestor", layout="wide")

# --- FUNCIONES NÚCLEO ---
def normalizar_texto(texto):
    if not texto: return ""
    texto = str(texto).upper().strip()
    return ''.join(c for c in unicodedata.normalize('NFD', texto)
                  if unicodedata.category(c) != 'Mn')

def conectar_google_sheet(nombre_archivo):
    try:
        scope = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
        s = st.secrets["gcp_service_account"]
        p_key = s["private_key"].replace("\\n", "\n")
        creds_info = {
            "type": s["type"], "project_id": s["project_id"],
            "private_key_id": s["private_key_id"], "private_key": p_key,
            "client_email": s["client_email"], "client_id": s["client_id"],
            "auth_uri": s["auth_uri"], "token_uri": s["token_uri"],
            "auth_provider_x509_cert_url": s["auth_provider_x509_cert_url"],
            "client_x509_cert_url": s["client_x509_cert_url"]
        }
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_info, scope)
        client = gspread.authorize(creds)
        return client.open(nombre_archivo).worksheet("Invitados")
    except Exception as e:
        st.error(f"Error conexión: {e}")
        return None

def cargar_datos(archivo):
    sheet = conectar_google_sheet(archivo)
    if sheet:
        df = get_as_dataframe(sheet, evaluate_formulas=True, dtype=str).dropna(how='all')
        df = df.loc[:, ~df.columns.str.contains('^Unnamed')]
        for col in ["ID", "Mesa", "Nombre", "Categoria", "Observaciones", "Asistio"]:
            if col not in df.columns: df[col] = ""
        return df.fillna("")
    return pd.DataFrame(columns=["ID", "Mesa", "Nombre", "Categoria", "Observaciones", "Asistio"])

def guardar_datos(df_to_save, archivo):
    sheet = conectar_google_sheet(archivo)
    if sheet:
        sheet.clear()
        set_with_dataframe(sheet, df_to_save.drop(columns=['Mesa_Num'], errors='ignore'))

# --- DISEÑO CSS ULTRA COMPACTO (GRIS/NEGRO) ---
st.markdown("""
    <style>
    .stApp { background-color: #ffffff; }
    .block-container { padding-top: 0.5rem !important; padding-bottom: 0rem !important; }
    
    /* Totales Mini */
    .total-black { background-color: #000; color: #fff; padding: 4px; border-radius: 4px; text-align: center; line-height: 1.1; }
    .total-grey { background-color: #f1f3f6; border: 1px solid #cbd5e0; padding: 4px; border-radius: 4px; text-align: center; color: #333; line-height: 1.1; font-size: 13px; font-weight: bold; }
    
    /* Título Compacto */
    .event-title { text-align: center; margin-top: -5px; margin-bottom: 8px; font-size: 18px; font-weight: bold; color: #000; text-transform: uppercase; }
    
    /* Cabecera de Mesa */
    .mesa-header { background-color: #000; color: #fff; padding: 6px 12px; font-weight: bold; margin-top: 10px; border-radius: 4px; display: flex; justify-content: space-between; font-size: 14px; }
    
    /* Inputs y Formularios */
    .stTextInput input { height: 32px !important; font-size: 14px !important; border-bottom: 1px solid #000 !important; }
    .stExpander { border: 1px solid #000 !important; border-radius: 5px !important; margin-bottom: 5px !important; }
    
    hr { margin: 10px 0px !important; }
    div[data-testid="stForm"] { padding: 10px !important; }
    
    #MainMenu, footer, header {visibility: hidden;}
    </style>
""", unsafe_allow_html=True)

# --- INICIALIZACIÓN ---
query_params = st.query_params
nombre_evento = query_params.get("id", "Boda Juan y Marta").replace("_", " ")

if 'df' not in st.session_state or st.session_state.get('last_event') != nombre_evento:
    st.session_state.df = cargar_datos(nombre_evento)
    st.session_state.last_event = nombre_evento

if "focus_key" not in st.session_state:
    st.session_state.focus_key = 0

if st.session_state.get("success_msg"):
    st.toast(st.session_state.success_msg, icon="✅")
    del st.session_state.success_msg

# --- CABECERA COMPACTA ---
c_l, c_c, c_r = st.columns([1.8, 1, 1.8])
with c_c:
    if os.path.exists("logonegro.jpg"):
        st.image("logonegro.jpg", width=100)

st.markdown(f"<div class='event-title'>{nombre_evento}</div>", unsafe_allow_html=True)

# --- PANEL DE TOTALES MINI (6 COLUMNAS - GRIS/NEGRO) ---
df_full = st.session_state.df
if not df_full.empty:
    # Contar mesas únicas ignorando vacías o mesa "0"
    mesas_reales = df_full[df_full['Mesa'].str.strip().str.upper() != "0"]['Mesa'].nunique()
    
    t0, t1, t2, t3, t4, t5 = st.columns(6)
    with t0: st.markdown(f"<div class='total-grey'><small>MESAS</small><br><b>{mesas_reales}</b></div>", unsafe_allow_html=True)
    with t1: st.markdown(f"<div class='total-black'><small>TOTAL</small><br><b>{len(df_full)}</b></div>", unsafe_allow_html=True)
    with t2: st.markdown(f"<div class='total-grey'><small>MAYOR</small><br>{len(df_full[df_full['Categoria']=='MAYOR'])}</div>", unsafe_allow_html=True)
    with t3: st.markdown(f"<div class='total-grey'><small>ADOL.</small><br>{len(df_full[df_full['Categoria']=='ADOLESCENTE'])}</div>", unsafe_allow_html=True)
    with t4: st.markdown(f"<div class='total-grey'><small>MENOR</small><br>{len(df_full[df_full['Categoria']=='MENOR'])}</div>", unsafe_allow_html=True)
    with t5: st.markdown(f"<div class='total-grey'><small>BEBÉ</small><br>{len(df_full[df_full['Categoria']=='BEBÉ'])}</div>", unsafe_allow_html=True)

st.markdown("<div style='margin-bottom: 10px;'></div>", unsafe_allow_html=True)

# --- FORMULARIO REGISTRO ---
with st.expander("➕ AÑADIR REGISTRO", expanded=True):
    with st.form("alta_central", clear_on_submit=True):
        f_m = st.text_input("N° MESA", key=f"mesa_{st.session_state.focus_key}")
        f_c = st.selectbox("CATEGORÍA", ["MAYOR", "ADOLESCENTE", "MENOR", "BEBÉ"])
        f_n = st.text_input("APELLIDO y nombre")
        f_o = st.text_input("OBSERVACIONES")
        
        if st.form_submit_button("📥 AÑADIR A LA LISTA", use_container_width=True):
            if f_n:
                nuevo = pd.DataFrame([{"ID": secrets.token_hex(3).upper(), 
                                       "Mesa": f_m if f_m else "0", 
                                       "Nombre": f_n.upper().strip(), 
                                       "Categoria": f_c, 
                                       "Observaciones": f_o.upper().strip(), 
                                       "Asistio": "NO"}])
                st.session_state.df = pd.concat([st.session_state.df, nuevo], ignore_index=True)
                guardar_datos(st.session_state.df, nombre_evento)
                st.session_state.focus_key += 1
                st.session_state.success_msg = f"Añadido: {f_n.upper()}"
                st.rerun()

# --- SCRIPT AUTOFOCO ---
components.html(
    f"""<script>
        function setFocus() {{
            var inputs = window.parent.document.querySelectorAll('input[type="text"]');
            if (inputs.length > 0) {{ inputs[0].focus(); }}
        }}
        setTimeout(setFocus, 300);
    </script>""", height=0
)

# --- BUSCADOR ---
col_b, col_g = st.columns([3, 1])
with col_b:
    q_raw = st.text_input("🔍 BUSCAR", key="search_input", placeholder="Nombre...")
    s_query = normalizar_texto(q_raw)
with col_g:
    st.markdown("<div style='margin-top:28px'></div>", unsafe_allow_html=True)
    if st.button("💾", use_container_width=True):
        guardar_datos(st.session_state.df, nombre_evento)
        st.rerun()

# --- LISTADO POR MESAS ---
df = st.session_state.df
if not df.empty:
    df_view = df[df['Nombre'].apply(lambda x: s_query in normalizar_texto(x))] if s_query else df.copy()
    df_view['Mesa_Num'] = pd.to_numeric(df_view['Mesa'], errors='coerce').fillna(0).astype(int)
    
    # Colores alto contraste para las filas
    colors = {"MAYOR": "#cbd5e0", "ADOLESCENTE": "#90cdf4", "MENOR": "#9ae6b4", "BEBÉ": "#feb2b2"}

    for m in sorted(df_view['Mesa_Num'].unique()):
        invs = df_view[df_view['Mesa_Num'] == m]
        st.markdown(f"<div class='mesa-header'><span>🪑 MESA {m if m > 0 else '0'}</span><span>{len(invs)} PERS.</span></div>", unsafe_allow_html=True)
        
        for idx, row in invs.iterrows():
            c_n, c_c, c_o, c_del = st.columns([3, 1.8, 1.8, 0.4])
            with c_n: 
                new_n = st.text_input(f"n_{idx}", row['Nombre'], label_visibility="collapsed")
                if new_n != row['Nombre']: st.session_state.df.at[idx, 'Nombre'] = new_n.upper().strip()
            with c_c:
                cat = row['Categoria'].upper()
                st.markdown(f'<style>div[data-baseweb="select"]:has(input[aria-label*="c_{idx}"]) {{ background-color: {colors.get(cat, "#FFF")} !important; }}</style>', unsafe_allow_html=True)
                new_c = st.selectbox(f"c_{idx}", ["MAYOR", "ADOLESCENTE", "MENOR", "BEBÉ"], index=["MAYOR", "ADOLESCENTE", "MENOR", "BEBÉ"].index(cat), label_visibility="collapsed")
                if new_c != row['Categoria']:
                    st.session_state.df.at[idx, 'Categoria'] = new_c
                    guardar_datos(st.session_state.df, nombre_evento); st.rerun()
            with c_o:
                new_o = st.text_input(f"o_{idx}", row['Observaciones'], label_visibility="collapsed", placeholder="Obs...")
                if new_o != row['Observaciones']: st.session_state.df.at[idx, 'Observaciones'] = new_o.upper().strip()
            with c_del:
                if st.button("🗑️", key=f"del_{idx}"):
                    st.session_state.df = st.session_state.df.drop(idx)
                    guardar_datos(st.session_state.df, nombre_evento); st.rerun()