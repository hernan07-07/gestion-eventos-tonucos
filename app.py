import streamlit as st
import pandas as pd
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from gspread_dataframe import get_as_dataframe, set_with_dataframe
import secrets
import unicodedata
import os

# 1. CONFIGURACIÓN
st.set_page_config(page_title="Gestor Grupo TONUCOS", layout="wide")

# --- FUNCIONES ---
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
    except Exception: return None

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

# --- DISEÑO CSS ---
st.markdown("""
    <style>
    .stApp { background-color: #ffffff; }
    .main-header { text-align: center; padding: 10px; border-bottom: 2px solid #000; margin-bottom: 20px; }
    .total-box { background-color: #000; color: #fff; padding: 10px; border-radius: 8px; text-align: center; }
    .total-sub { background-color: #f1f3f6; border: 1px solid #ddd; padding: 10px; border-radius: 8px; text-align: center; color: #333; }
    .mesa-header { background-color: #000; color: #fff; padding: 8px 15px; font-weight: bold; margin-top: 15px; border-radius: 5px; display: flex; justify-content: space-between; }
    .stTextInput input { border: none !important; border-bottom: 2px solid #000 !important; border-radius: 0px !important; }
    div[data-baseweb="select"] { border-radius: 8px !important; }
    #MainMenu, footer, header {visibility: hidden;}
    </style>
""", unsafe_allow_html=True)

# --- INICIALIZACIÓN ---
query_params = st.query_params
nombre_evento = query_params.get("id", "Boda Juan y Marta").replace("_", " ")

if 'df' not in st.session_state or st.session_state.get('last_event') != nombre_evento:
    st.session_state.df = cargar_datos(nombre_evento)
    st.session_state.last_event = nombre_evento

if st.session_state.get("do_refresh"):
    st.session_state.search_input = ""
    st.session_state.do_refresh = False

# --- CABECERA CON LOGO ---
col_l, col_c, col_r = st.columns([1, 2, 1])
with col_c:
    if os.path.exists("logonegro.jpg"):
        st.image("logonegro.jpg", use_container_width=True)
    st.markdown(f"<h2 style='text-align: center; margin-top: -20px;'>{nombre_evento.upper()}</h2>", unsafe_allow_html=True)

# --- PANEL DE TOTALES ---
df_full = st.session_state.df
if not df_full.empty:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.markdown(f"<div class='total-box'><small>TOTAL</small><br><b>{len(df_full)}</b></div>", unsafe_allow_html=True)
    c2.markdown(f"<div class='total-sub'><small>MAYOR</small><br><b>{len(df_full[df_full['Categoria']=='MAYOR'])}</b></div>", unsafe_allow_html=True)
    c3.markdown(f"<div class='total-sub'><small>ADOL.</small><br><b>{len(df_full[df_full['Categoria']=='ADOLESCENTE'])}</b></div>", unsafe_allow_html=True)
    c4.markdown(f"<div class='total-sub'><small>MENOR</small><br><b>{len(df_full[df_full['Categoria']=='MENOR'])}</b></div>", unsafe_allow_html=True)
    c5.markdown(f"<div class='total-sub'><small>BEBÉ</small><br><b>{len(df_full[df_full['Categoria']=='BEBÉ'])}</b></div>", unsafe_allow_html=True)

# --- BUSCADOR Y ACCIONES ---
st.markdown("<br>", unsafe_allow_html=True)
col_b, col_g = st.columns([3, 1])
with col_b:
    q_raw = st.text_input("🔍 BUSCAR INVITADO", key="search_input")
    s_query = normalizar_texto(q_raw)
with col_g:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("💾 GUARDAR Y REFRESCAR", use_container_width=True):
        guardar_datos(st.session_state.df, nombre_evento)
        st.session_state.do_refresh = True
        st.rerun()

# --- SIDEBAR ---
with st.sidebar:
    if os.path.exists("logonegro.jpg"):
        st.image("logonegro.jpg")
    st.markdown("---")
    st.markdown("### 🖋️ NUEVO REGISTRO")
    with st.form("alta", clear_on_submit=True):
        f_m = st.text_input("MESA")
        f_c = st.selectbox("TIPO", ["MAYOR", "ADOLESCENTE", "MENOR", "BEBÉ"])
        f_n = st.text_input("NOMBRE")
        f_o = st.text_input("NOTAS")
        if st.form_submit_button("📥 AÑADIR INVITADO", use_container_width=True):
            if f_n:
                nuevo = pd.DataFrame([{"ID": secrets.token_hex(3).upper(), "Mesa": f_m if f_m else "0", "Nombre": f_n.upper().strip(), "Categoria": f_c, "Observaciones": f_o.upper().strip(), "Asistio": "NO"}])
                st.session_state.df = pd.concat([st.session_state.df, nuevo], ignore_index=True)
                guardar_datos(st.session_state.df, nombre_evento); st.rerun()

# --- LISTADO ---
df = st.session_state.df
if not df.empty:
    df_view = df[df['Nombre'].apply(lambda x: s_query in normalizar_texto(x))] if s_query else df.copy()
    df_view['Mesa_Num'] = pd.to_numeric(df_view['Mesa'], errors='coerce').fillna(0).astype(int)
    
    colors = {"MAYOR": "#F0F2F6", "ADOLESCENTE": "#D1E3FF", "MENOR": "#D1FFD7", "BEBÉ": "#FFD1F0"}

    for m in sorted(df_view['Mesa_Num'].unique()):
        invs = df_view[df_view['Mesa_Num'] == m]
        st.markdown(f"<div class='mesa-header'><span>🪑 MESA {m if m > 0 else '0'}</span><span>{len(invs)} PERS.</span></div>", unsafe_allow_html=True)
        
        for idx, row in invs.iterrows():
            c_n, c_c, c_o, c_del = st.columns([4, 1.8, 2.5, 0.4])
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
                new_o = st.text_input(f"o_{idx}", row['Observaciones'], label_visibility="collapsed", placeholder="Notas...")
                if new_o != row['Observaciones']: st.session_state.df.at[idx, 'Observaciones'] = new_o.upper().strip()
            with c_del:
                if st.button("🗑️", key=f"del_{idx}"):
                    st.session_state.df = st.session_state.df.drop(idx)
                    guardar_datos(st.session_state.df, nombre_evento); st.rerun()