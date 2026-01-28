import reflex as rx
import pandas as pd
from sqlalchemy import create_engine, text
from fpdf import FPDF
import os

# --- 1. CONFIGURAÇÃO DO BANCO DE DADOS ---
# Caminho absoluto para evitar erros no Docker
DB_PATH = os.path.join(os.getcwd(), "ramais.db")
CONN_STR = f"sqlite:///{DB_PATH}"
engine = create_engine(CONN_STR)

# Garante que a tabela existe na inicialização
def inicializar_banco():
    with engine.connect() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS ramal (
                "Ramal" TEXT,
                "Nome" TEXT,
                "Setor" TEXT
            )
        """))
        conn.commit()

inicializar_banco()

# --- 2. ESTADO (BACKEND) ---
class State(rx.State):
    """Gerencia toda a lógica, dados e login."""
    
    # Dados da Tabela
    lista_ramais: list[dict] = []
    busca: str = ""
    
    # Controle de Login Admin
    usuario_logado: bool = False
    senha_input: str = ""
    
    # Campos para Adicionar Novo Ramal
    novo_nome: str = ""
    novo_ramal: str = ""
    novo_setor: str = ""

    def load_data(self):
        """Lê o banco de dados e atualiza a lista."""
        try:
            df = pd.read_sql("SELECT * FROM ramal", engine)
            # Filtro de busca
            if self.busca:
                mask = df.astype(str).apply(lambda x: x.str.contains(self.busca, case=False)).any(axis=1)
                df = df[mask]
            self.lista_ramais = df.to_dict('records')
        except Exception:
            self.lista_ramais = []

    def check_login(self):
        """Valida a senha do admin."""
        if self.senha_input == "admin123":
            self.usuario_logado = True
            self.senha_input = ""
        else:
            return rx.window_alert("Senha Incorreta!")

    def logout(self):
        self.usuario_logado = False

    def adicionar_ramal(self):
        """Insere novo ramal no SQLite."""
        if not self.novo_ramal or not self.novo_setor:
            return rx.window_alert("Preencha Ramal e Setor!")
            
        with engine.connect() as conn:
            conn.execute(
                text("INSERT INTO ramal (Ramal, Nome, Setor) VALUES (:r, :n, :s)"),
                {"r": self.novo_ramal, "n": self.novo_nome, "s": self.novo_setor}
            )
            conn.commit()
        
        # Limpa campos e atualiza tabela
        self.novo_ramal = ""
        self.novo_nome = ""
        self.novo_setor = ""
        self.load_data()
        return rx.window_alert("Ramal adicionado!")

    def deletar_ramal(self, ramal_val: str):
        """Remove um ramal pelo número."""
        with engine.connect() as conn:
            conn.execute(text("DELETE FROM ramal WHERE Ramal = :r"), {"r": ramal_val})
            conn.commit()
        self.load_data()

    def baixar_pdf(self):
        """Gera PDF na pasta assets e libera download."""
        df = pd.read_sql("SELECT * FROM ramal", engine)
        
        pdf = FPDF()
        pdf.add_page()
        
        # Cabeçalho
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(0, 10, "LISTA DE RAMAIS", ln=True, align='C')
        pdf.ln(5)
        
        # Tabela Simples
        pdf.set_font("Arial", size=12)
        for _, row in df.iterrows():
            texto = f"{row['Ramal']}  |  {row['Nome']}  |  {row['Setor']}"
            pdf.cell(0, 10, texto, border=1, ln=True)
            
        # Salva na pasta assets (que é pública no Reflex)
        os.makedirs("assets", exist_ok=True)
        pdf.output("assets/lista_ramais.pdf")
        
        # Retorna evento de download
        return rx.download(url="/lista_ramais.pdf")

# --- 3. INTERFACE (FRONTEND) ---

def index():
    """Página Pública de Consulta"""
    return rx.container(
        rx.vstack(
            rx.heading("📞 Ramais da Empresa", size="8"),
            
            rx.hstack(
                rx.input(
                    placeholder="Buscar ramal, nome ou setor...",
                    on_change=State.set_busca,
                    width="100%"
                ),
                rx.button("🔍", on_click=State.load_data),
            ),
            
            # Tabela
            rx.table.root(
                rx.table.header(
                    rx.table.row(
                        rx.table.column_header_cell("Ramal"),
                        rx.table.column_header_cell("Nome"),
                        rx.table.column_header_cell("Setor"),
                    )
                ),
                rx.table.body(
                    rx.foreach(
                        State.lista_ramais,
                        lambda row: rx.table.row(
                            rx.table.cell(row["Ramal"]),
                            rx.table.cell(row["Nome"]),
                            rx.table.cell(row["Setor"]),
                        )
                    )
                ),
                width="100%",
                variant="surface"
            ),
            
            rx.divider(),
            rx.link("Área Administrativa ->", href="/admin", color="gray"),
            
            spacing="5",
            padding="2em",
            max_width="800px"
        ),
        on_mount=State.load_data
    )

def admin():
    """Página Privada de Admin"""
    return rx.center(
        rx.cond(
            State.usuario_logado,
            
            # --- TELA DE ADMIN (SE LOGADO) ---
            rx.vstack(
                rx.hstack(
                    rx.heading("⚙️ Gestão de Ramais"),
                    rx.spacer(),
                    rx.button("Sair / Logout", on_click=State.logout, color_scheme="red"),
                    width="100%"
                ),
                rx.divider(),
                
                # Formulário
                rx.text("Adicionar Novo Ramal", weight="bold"),
                rx.flex(
                    rx.input(placeholder="Ramal", value=State.novo_ramal, on_change=State.set_novo_ramal),
                    rx.input(placeholder="Nome", value=State.novo_nome, on_change=State.set_novo_nome),
                    rx.input(placeholder="Setor", value=State.novo_setor, on_change=State.set_novo_setor),
                    rx.button("Salvar", on_click=State.adicionar_ramal),
                    spacing="3",
                    flex_direction=["column", "row"]
                ),
                
                rx.divider(),
                
                # Lista para Excluir
                rx.text("Ramais Cadastrados (Clique na lixeira para excluir)", size="2", color="gray"),
                rx.scroll_area(
                    rx.foreach(
                        State.lista_ramais,
                        lambda row: rx.hstack(
                            rx.text(row["Ramal"], weight="bold", width="80px"),
                            rx.text(row["Nome"], width="150px"),
                            rx.text(row["Setor"], width="150px"),
                            rx.spacer(),
                            rx.button("🗑️", on_click=lambda: State.deletar_ramal(row["Ramal"]), color_scheme="ruby", variant="soft"),
                            padding="2",
                            border_bottom="1px solid #eee"
                        )
                    ),
                    height="300px"
                ),
                
                rx.button("🖨️ Baixar PDF Atualizado", on_click=State.baixar_pdf, width="100%", size="3", margin_top="4"),
                
                padding="2em",
                background_color="white",
                border_radius="10px",
                shadow="lg",
                max_width="800px",
                on_mount=State.load_data
            ),
            
            # --- TELA DE LOGIN (SE NÃO LOGADO) ---
            rx.vstack(
                rx.heading("🔒 Acesso Restrito"),
                rx.input(type="password", placeholder="Senha de Admin", on_change=State.set_senha_input),
                rx.button("Entrar", on_click=State.check_login, width="100%"),
                rx.link("← Voltar para Consulta", href="/"),
                padding="3em",
                border="1px solid #ddd",
                border_radius="10px",
                background_color="white"
            )
        ),
        height="100vh",
        background_color="#f5f5f5"
    )

# Configuração das Rotas
app = rx.App()
app.add_page(index, route="/", title="Ramais - Consulta")
app.add_page(admin, route="/admin", title="Ramais - Admin")