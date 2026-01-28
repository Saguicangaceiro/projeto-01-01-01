import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, text, inspect
from fpdf import FPDF
import os

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Ramais Valedourado", layout="wide", page_icon="📞")

# --- BANCO DE DADOS ---
# Garante que o diretório instance existe
if not os.path.exists('instance'):
    os.makedirs('instance')

DB_PATH = "instance/ramais.db"
CONN_STR = f"sqlite:///{DB_PATH}"
engine = create_engine(CONN_STR)

# --- FUNÇÕES AUXILIARES ---

def inicializar_banco():
    """Cria a tabela e importa lista_ramais.txt se o banco estiver vazio."""
    inspector = inspect(engine)
    
    # 1. Verifica se a tabela existe, se não, cria
    if not inspector.has_table("ramal"):
        with engine.connect() as conn:
            # Cria tabela simples
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS ramal (
                    "Ramal" TEXT,
                    "Nome" TEXT,
                    "Setor" TEXT
                )
            """))
            conn.commit()
            
    # 2. Verifica se está vazia e tenta importar do TXT
    df_existente = pd.read_sql("SELECT count(*) as qtd FROM ramal", engine)
    if df_existente.iloc[0]['qtd'] == 0:
        if os.path.exists("lista_ramais.txt"):
            try:
                # Lê o arquivo TXT que usa ';' como separador
                df_import = pd.read_csv("lista_ramais.txt", sep=";", names=["Ramal", "Nome", "Setor"], comment='#', encoding="utf-8")
                # Salva no banco
                df_import.to_sql('ramal', engine, if_exists='append', index=False)
                st.toast("✅ Banco de dados inicializado com lista_ramais.txt!", icon="🚀")
            except Exception as e:
                st.error(f"Erro ao importar lista inicial: {e}")
        else:
            # Cria um registro de exemplo se não tiver arquivo
            pd.DataFrame({'Ramal': ['000'], 'Nome': ['Admin'], 'Setor': ['TI']}).to_sql('ramal', engine, if_exists='append', index=False)

def gerar_pdf(df):
    """Gera o PDF para impressão."""
    pdf = FPDF()
    pdf.add_page()
    
    # Cabeçalho
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "LISTA DE RAMAIS - VALEDOURADO", ln=True, align='C')
    pdf.set_font("Arial", size=10)
    pdf.cell(0, 10, "Documento de Uso Interno", ln=True, align='C')
    pdf.ln(5)
    
    # Tabela
    pdf.set_font("Arial", 'B', 10)
    col_w = [30, 90, 70] # Largura das colunas
    pdf.cell(col_w[0], 8, "Ramal", 1)
    pdf.cell(col_w[1], 8, "Nome", 1)
    pdf.cell(col_w[2], 8, "Setor", 1)
    pdf.ln()
    
    # Linhas
    pdf.set_font("Arial", size=10)
    for _, row in df.iterrows():
        # Converte para string e trata nulos
        r = str(row['Ramal']) if pd.notna(row['Ramal']) else ""
        n = str(row['Nome']) if pd.notna(row['Nome']) else ""
        s = str(row['Setor']) if pd.notna(row['Setor']) else ""
        
        pdf.cell(col_w[0], 8, r[:15], 1) # Limita caracteres para não quebrar layout
        pdf.cell(col_w[1], 8, n[:40], 1)
        pdf.cell(col_w[2], 8, s[:30], 1)
        pdf.ln()
        
    return pdf.output(dest='S').encode('latin-1')

# --- INICIALIZAÇÃO ---
inicializar_banco()

# --- INTERFACE ---
st.title("📞 Lista de Ramais")

# Carrega Dados
df_ramais = pd.read_sql("SELECT * FROM ramal", engine)

aba_busca, aba_admin = st.tabs(["🔍 Buscar Ramal", "⚙️ Painel Admin"])

with aba_busca:
    termo = st.text_input("Digite nome, setor ou ramal para buscar:", placeholder="Ex: Financeiro")
    
    if termo:
        mask = df_ramais.astype(str).apply(lambda x: x.str.contains(termo, case=False)).any(axis=1)
        df_exibicao = df_ramais[mask]
    else:
        df_exibicao = df_ramais
        
    st.dataframe(df_exibicao, hide_index=True, use_container_width=True, height=600)

with aba_admin:
    col1, col2 = st.columns([1, 2])
    with col1:
        senha = st.text_input("Senha de Acesso", type="password")
    
    if senha == "admin123": # Altere a senha aqui se quiser
        st.success("Modo de Edição: Habilitado")
        
        # Editor de Dados
        df_editado = st.data_editor(
            df_ramais,
            num_rows="dynamic",
            hide_index=True,
            use_container_width=True,
            key="editor_ramais"
        )
        
        col_btn_save, col_btn_print = st.columns(2)
        
        with col_btn_save:
            if st.button("💾 Salvar Alterações no Banco", type="primary"):
                df_editado.to_sql('ramal', engine, if_exists='replace', index=False)
                st.toast("Dados salvos com sucesso!", icon="✅")
                st.rerun()
                
        with col_btn_print:
            # Botão de download do PDF
            pdf_bytes = gerar_pdf(df_editado)
            st.download_button(
                label="🖨️ Baixar PDF para Impressão",
                data=pdf_bytes,
                file_name="ramais_valedourado.pdf",
                mime="application/pdf"
            )
    elif senha:
        st.error("Senha incorreta.")