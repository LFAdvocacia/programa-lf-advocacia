import streamlit as st
import pandas as pd
import os
import glob
from datetime import date, datetime, timedelta
import urllib.parse
from PIL import Image
import sys
import io

# Importações para geração do PDF formatado
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

# Componente de Editor de Texto Rico (Cores, Negrito, Tarjas)
try:
    from streamlit_quill import st_quill
    HAS_QUILL = True
except ImportError:
    HAS_QUILL = False

# Configuração da página
st.set_page_config(
    page_title="LF - Advocacia Previdenciária",
    page_icon="⚖️",
    layout="wide"
)

# Estilização Preto e Dourado (LF Advocacia)
st.markdown("""
    <style>
    .main { background-color: #0E0E0E; color: #FFFFFF; }
    .stButton>button { background-color: #C5A059; color: #000000; font-weight: bold; border-radius: 5px; width: 100%; }
    .header-box { text-align: center; padding: 15px; border-bottom: 2px solid #C5A059; margin-bottom: 20px; }
    h1, h2, h3 { color: #C5A059 !important; }
    </style>
""", unsafe_allow_html=True)

ARQUIVO_DADOS = "clientes_lf.csv"

# Lista base padronizada de pretensões previdenciárias
PRETENSOES_BASE = [
    "Aposentadoria Especial",
    "Aposentadoria por Idade Rural",
    "Aposentadoria por Idade Urbana",
    "Aposentadoria por Invalidez / Incapacidade Permanente",
    "Aposentadoria por Tempo de Contribuição",
    "Auxílio-Acidente",
    "Auxílio-Doença / Incapacidade Temporária",
    "Auxílio-Reclusão",
    "BPC / LOAS - Deficiente",
    "BPC / LOAS - Idoso",
    "Pensão por Morte",
    "Planejamento Previdenciário",
    "Revisão de Benefício",
    "Salário-Maternidade"
]

ETAPAS_FUNIL = [
    "Atendimento Inicial",
    "Aguardando Documentos",
    "Requerimento Administrativo (INSS)",
    "Ação Judicial",
    "Exigência Pendente",
    "Concluído / Deferido"
]

def obter_base_e_pretensoes():
    if os.path.exists(ARQUIVO_DADOS):
        df = pd.read_csv(ARQUIVO_DADOS, dtype=str)
    else:
        df = pd.DataFrame(columns=[
            "ID", "Cliente", "Telefone", "Origem", "Pretensão", 
            "Potencial", "Prioridade", "Data_Lembrete", "Responsável", "Status", "Fase", "Obs"
        ])

    if "ID" not in df.columns:
        df.insert(0, "ID", range(1, len(df) + 1))
    if "Fase" not in df.columns:
        df["Fase"] = "Atendimento Inicial"

    df["ID"] = pd.to_numeric(df["ID"], errors="coerce").fillna(1).astype(int)
    df["Telefone"] = df["Telefone"].astype(str)

    pretensoes_existentes = set(PRETENSOES_BASE)
    if "Pretensão" in df.columns:
        novas = df["Pretensão"].dropna().str.strip().tolist()
        pretensoes_existentes.update([p for p in novas if p and p != "nan" and p != ""])

    lista_ordenada = [""] + sorted(list(pretensoes_existentes)) + ["Outro..."]
    
    return df, lista_ordenada

df_tarefas, OPCOES_PRETENSAO = obter_base_e_pretensoes()

def emitir_alerta_pc():
    try:
        if sys.platform == "win32":
            import winsound
            winsound.Beep(1000, 250)
            winsound.Beep(1200, 250)
            winsound.Beep(1500, 400)
    except Exception:
        pass

def gerar_pdf_relatorio(df, titulo_relatorio):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        rightMargin=20, leftMargin=20, topMargin=20, bottomMargin=20
    )
    elements = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'DocTitle', parent=styles['Heading1'], fontSize=16, leading=20,
        textColor=colors.HexColor("#C5A059"), alignment=1, spaceAfter=10
    )
    elements.append(Paragraph("LF - ADVOCACIA PREVIDENCIÁRIA", title_style))
    
    subtitle_style = ParagraphStyle(
        'DocSubTitle', parent=styles['Heading2'], fontSize=12, leading=15,
        textColor=colors.black, alignment=1, spaceAfter=15
    )
    elements.append(Paragraph(f"{titulo_relatorio} - Data: {date.today().strftime('%d/%m/%Y')}", subtitle_style))

    colunas_exibir = ["ID", "Cliente", "Telefone", "Pretensão", "Fase", "Data_Lembrete", "Responsável", "Status"]
    df_pdf = df[[col for col in colunas_exibir if col in df.columns]].fillna("")

    cell_style = ParagraphStyle('CellText', fontSize=8, leading=10, textColor=colors.black)
    header_style = ParagraphStyle('HeaderText', fontSize=9, leading=11, textColor=colors.whitesmoke, fontName='Helvetica-Bold')

    data_table = [[Paragraph(col, header_style) for col in df_pdf.columns]]

    for _, row in df_pdf.iterrows():
        row_data = [Paragraph(str(row[col]), cell_style) for col in df_pdf.columns]
        data_table.append(row_data)

    col_widths = [30, 140, 85, 170, 110, 70, 95, 60]

    tabela = Table(data_table, colWidths=col_widths, repeatRows=1)
    tabela.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0E0E0E")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#C5A059")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9F9F9")]),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
    ]))

    elements.append(tabela)
    doc.build(elements)
    buffer.seek(0)
    return buffer

# Logomarca
logo_img = None
nomes_logo = ["logo.png", "logo.jpg", "FOTO PERFIL INSTAGRAM2.png", "FOTO PERFIL INSTAGRAM2.PNG"]

for nome in nomes_logo:
    if os.path.exists(nome):
        logo_img = Image.open(nome)
        break

if logo_img is None:
    imagens = glob.glob("*.png") + glob.glob("*.jpg") + glob.glob("*.jpeg")
    if imagens:
        logo_img = Image.open(imagens[0])

# Cabeçalho
col_logo, col_titulo = st.columns([1, 4])
with col_logo:
    if logo_img:
        st.image(logo_img, width=140)
    else:
        st.title("⚖️")

with col_titulo:
    st.markdown("""
        <div style="text-align: left; padding-top: 5px;">
            <h1 style="margin: 0; font-size: 2.2em;">LF - ADVOCACIA PREVIDENCIÁRIA</h1>
            <p style="margin: 5px 0; color: #D4AF37;"><b>Dr. Luiz Fragoso (OAB/RN 14.736) | Dra. Kelly Dayanne (OAB/RN 9.993)</b></p>
            <p style="margin: 0; color: #CCCCCC;">📞 WhatsApp / Tel do Escritório: (84) 99878-1111</p>
        </div>
    """, unsafe_allow_html=True)

st.divider()

# Cálculo de Prazos
hoje_str = date.today().strftime("%Y-%m-%d")
atrasados = df_tarefas[(df_tarefas["Data_Lembrete"] < hoje_str) & (df_tarefas["Status"] == "Pendente")]

if "programa_iniciado" not in st.session_state:
    st.session_state["programa_iniciado"] = True
    if not atrasados.empty:
        emitir_alerta_pc()

col_alerta_text, col_alerta_btn = st.columns([3, 1])

with col_alerta_text:
    if not atrasados.empty:
        st.error(f"🚨 **ALERTA DE PRAZO:** Existe(m) **{len(atrasados)}** atendimento(s) com PRAZO EXTRAPOLADO/VENCIDO!")
    else:
        st.success("✅ **TODOS OS PRAZOS EM DIA:** Nenhum atendimento pendente em atraso no momento.")

with col_alerta_btn:
    if st.button("🔔 Checar Prazos Agora"):
        if not atrasados.empty:
            emitir_alerta_pc()
            st.warning(f"Existem {len(atrasados)} prazos estourados!")
        else:
            st.info("Nenhum prazo em atraso.")

if not atrasados.empty:
    msg_escritorio = f"🚨 *ALERTA LF ADVOCACIA - PRAZOS EXTRAPOLADOS!*\n\nExistem {len(atrasados)} clientes com prazo de resposta estourado:\n"
    for _, row_a in atrasados.iterrows():
        msg_escritorio += f"• *{row_a['Cliente']}* ({row_a['Pretensão']}) - Prazo: {row_a['Data_Lembrete']} | Resp: {row_a['Responsável']}\n"
    
    link_escritorio = f"https://wa.me/5584998781111?text={urllib.parse.quote(msg_escritorio)}"
    st.markdown(f'<a href="{link_escritorio}" target="_blank"><button style="background-color:#FF3333; color:white; border:none; padding:8px 12px; border-radius:5px; font-weight:bold; cursor:pointer; margin-bottom:15px;">⚠️ Notificar Equipe no WhatsApp (84 99878-1111)</button></a>', unsafe_allow_html=True)

# Menu Lateral
st.sidebar.markdown("### 🏛️ LF Advocacia")
if logo_img:
    st.sidebar.image(logo_img, use_container_width=True)

st.sidebar.header("➕ Cadastrar Atendimento")
with st.sidebar.form("form_cadastro", clear_on_submit=True):
    cliente = st.text_input("Nome do Cliente")
    telefone = st.text_input("Telefone / Zap (Ex: 84999998888)")
    origem = st.selectbox("Origem do Contato", ["WhatsApp", "Ligação", "Visita Presencial", "Indicação"])
    
    # Pretensão iniciando em branco por padrão
    pretensao_sel = st.selectbox("Pretensão Previdenciária", OPCOES_PRETENSAO, index=0)
    pretensao_outra = ""
    if pretensao_sel == "Outro...":
        pretensao_outra = st.text_input("Digite a Nova Pretensão:")
    
    fase_inicial = st.selectbox("Fase do Atendimento", ETAPAS_FUNIL, index=0)
    potencial = st.selectbox("Potencial Financeiro / Êxito", ["Alta", "Média", "Baixa"])
    prioridade = st.selectbox("Prioridade", ["Urgente", "Normal", "Baixa"])
    data_lembrete = st.date_input("Data Limite / Prazo de Retorno", date.today())
    responsavel = st.selectbox("Advogado Responsável", ["Luiz Fragoso", "Kelly Dayanne", "Ambos"])
    obs = st.text_area("Observações / Pendências de Docs")
    
    salvar = st.form_submit_button("💾 Salvar Atendimento")

if salvar and cliente:
    pretensao_final = pretensao_outra.strip() if pretensao_sel == "Outro..." else pretensao_sel
    novo_id = int(df_tarefas["ID"].max() + 1) if not df_tarefas.empty else 1
    nova_linha = pd.DataFrame([{
        "ID": novo_id, "Cliente": str(cliente), "Telefone": str(telefone), "Origem": str(origem),
        "Pretensão": str(pretensao_final), "Potencial": str(potencial), "Prioridade": str(prioridade),
        "Data_Lembrete": data_lembrete.strftime("%Y-%m-%d"), "Responsável": str(responsavel),
        "Status": "Pendente", "Fase": str(fase_inicial), "Obs": str(obs)
    }])
    df_tarefas = pd.concat([df_tarefas, nova_linha], ignore_index=True)
    df_tarefas.to_csv(ARQUIVO_DADOS, index=False)
    st.sidebar.success(f"Atendimento do(a) {cliente} cadastrado!")
    st.rerun()

st.sidebar.divider()
if st.sidebar.button("🔴 Finalizar Programa / Encerrar Rotina"):
    emitir_alerta_pc()
    st.sidebar.success("Rotina encerrada! Você pode fechar o navegador.")

# Abas do Sistema
aba_tarefas, aba_busca, aba_calc, aba_editar_tabela, aba_relatorios = st.tabs([
    "📋 Painel de Tarefas", "🔍 Busca Rápida", "🧮 Calculadora de Prazos", "✏️ Editar Registros", "📊 Relatórios"
])

# ABA 1: PAINEL DE TAREFAS
with aba_tarefas:
    st.subheader("📌 Acompanhamento de Clientes e Pretensões")
    
    if not df_tarefas.empty:
        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            filtro_status = st.selectbox("Filtrar por Status", ["Todos", "Pendente", "Concluído"])
        with col_f2:
            filtro_resp = st.selectbox("Filtrar por Advogado", ["Todos", "Luiz Fragoso", "Kelly Dayanne"])
        with col_f3:
            filtro_fase = st.selectbox("Filtrar por Fase", ["Todas"] + ETAPAS_FUNIL)
        
        df_exibir = df_tarefas.copy()
        if filtro_status != "Todos":
            df_exibir = df_exibir[df_exibir["Status"] == filtro_status]
        if filtro_resp != "Todos":
            df_exibir = df_exibir[df_exibir["Responsável"] == filtro_resp]
        if filtro_fase != "Todas":
            df_exibir = df_exibir[df_exibir["Fase"] == filtro_fase]

        for idx, row in df_exibir.iterrows():
            is_vencido = (str(row["Data_Lembrete"]) < hoje_str) and (row["Status"] == "Pendente")
            border_color = "#FF3333" if is_vencido else "#C5A059"
            
            with st.container():
                st.markdown(f'<div style="border-left: 5px solid {border_color}; padding-left: 10px; margin-bottom: 10px;">', unsafe_allow_html=True)
                c1, c2, c3, c4 = st.columns([3, 3, 2, 3])
                
                with c1:
                    st.write(f"👤 **{row['Cliente']}** (ID: {row['ID']})")
                    st.caption(f"📞 {row['Telefone']} | Origem: {row['Origem']}")
                    st.caption(f"🏷️ Fase: **{row.get('Fase', 'Atendimento Inicial')}**")
                    st.markdown(f"📝 Obs: {row['Obs']}", unsafe_allow_html=True)
                
                with c2:
                    st.write(f"⚖️ Pretensão: **{row['Pretensão']}**")
                    st.write(f"💰 Potencial: **{row['Potencial']}**")
                
                with c3:
                    st.write(f"📅 Prazo: **{row['Data_Lembrete']}** {'🚨 (VENCIDO)' if is_vencido else ''}")
                    st.write(f"👨‍⚖️ Resp: **{row['Responsável']}**")
                    st.write(f"Status: **{row['Status']}**")

                with c4:
                    num_limpo = ''.join(filter(str.isdigit, str(row['Telefone'])))
                    if not num_limpo.startswith("55") and len(num_limpo) >= 10:
                        num_limpo = f"55{num_limpo}"
                    msg_cli = urllib.parse.quote(f"Olá, {row['Cliente']}! Aqui é do escritório LF Advocacia Previdenciária. Estamos entrando em contato para dar andamento ao seu pedido de {row['Pretensão']}.")
                    link_cli = f"https://wa.me/{num_limpo}?text={msg_cli}"
                    
                    st.markdown(f'<a href="{link_cli}" target="_blank"><button style="background-color:#25D366; color:white; border:none; padding:6px; border-radius:5px; font-weight:bold; cursor:pointer; width:100%; margin-bottom:5px;">💬 Zap Cliente</button></a>', unsafe_allow_html=True)
                    
                    col_b1, col_b2 = st.columns(2)
                    with col_b1:
                        if st.button("✅ Concluir", key=f"btn_conc_{row['ID']}"):
                            df_tarefas.loc[df_tarefas["ID"] == row["ID"], "Status"] = "Concluído"
                            df_tarefas.to_csv(ARQUIVO_DADOS, index=False)
                            st.rerun()
                    with col_b2:
                        if st.button("🗑️ Excluir", key=f"btn_del_{row['ID']}"):
                            df_tarefas = df_tarefas[df_tarefas["ID"] != row["ID"]]
                            df_tarefas.to_csv(ARQUIVO_DADOS, index=False)
                            st.success("Excluído com sucesso!")
                            st.rerun()
                
                # EDIÇÃO COM EDITOR DE TEXTO FORMATADO (CORES, NEGRITO, TARJAS)
                with st.expander(f"✏️ Editar dados do(a) {row['Cliente']}"):
                    with st.form(key=f"form_edit_{row['ID']}"):
                        e_cliente = st.text_input("Nome", value=str(row["Cliente"]))
                        e_telefone = st.text_input("Telefone", value=str(row["Telefone"]))
                        
                        idx_pret = OPCOES_PRETENSAO.index(row["Pretensão"]) if row["Pretensão"] in OPCOES_PRETENSAO else 0
                        e_pretensao_sel = st.selectbox("Pretensão", OPCOES_PRETENSAO, index=idx_pret)
                        e_pretensao_outra = ""
                        if e_pretensao_sel == "Outro...":
                            val_outra = row["Pretensão"] if row["Pretensão"] not in OPCOES_PRETENSAO else ""
                            e_pretensao_outra = st.text_input("Especifique a Pretensão:", value=val_outra)
                        
                        idx_fase = ETAPAS_FUNIL.index(row["Fase"]) if "Fase" in row and row["Fase"] in ETAPAS_FUNIL else 0
                        e_fase = st.selectbox("Fase do Processo", ETAPAS_FUNIL, index=idx_fase)
                        e_potencial = st.selectbox("Potencial", ["Alta", "Média", "Baixa"], index=["Alta", "Média", "Baixa"].index(row["Potencial"]) if row["Potencial"] in ["Alta", "Média", "Baixa"] else 0)
                        
                        try:
                            dt_val = datetime.strptime(str(row["Data_Lembrete"]), "%Y-%m-%d").date()
                        except Exception:
                            dt_val = date.today()
                            
                        e_data = st.date_input("Novo Prazo", value=dt_val)
                        e_resp = st.selectbox("Responsável", ["Luiz Fragoso", "Kelly Dayanne", "Ambos"], index=["Luiz Fragoso", "Kelly Dayanne", "Ambos"].index(row["Responsável"]) if row["Responsável"] in ["Luiz Fragoso", "Kelly Dayanne", "Ambos"] else 0)
                        e_status = st.selectbox("Status", ["Pendente", "Concluído"], index=0 if row["Status"] == "Pendente" else 1)
                        
                        st.markdown("**Observações / Pendências de Docs (Suporta Cores, Negrito e Destaques HTML):**")
                        e_obs = st.text_area("Observações", value=str(row["Obs"]) if pd.notna(row["Obs"]) else "", height=120)
                        
                        if st.form_submit_button("💾 Salvar Alterações"):
                            e_pret_final = e_pretensao_outra.strip() if e_pretensao_sel == "Outro..." else e_pretensao_sel
                            idx_alvo = df_tarefas[df_tarefas["ID"] == row["ID"]].index
                            if not idx_alvo.empty:
                                i = idx_alvo[0]
                                df_tarefas.at[i, "Cliente"] = str(e_cliente)
                                df_tarefas.at[i, "Telefone"] = str(e_telefone)
                                df_tarefas.at[i, "Pretensão"] = str(e_pret_final)
                                df_tarefas.at[i, "Fase"] = str(e_fase)
                                df_tarefas.at[i, "Potencial"] = str(e_potencial)
                                df_tarefas.at[i, "Data_Lembrete"] = e_data.strftime("%Y-%m-%d")
                                df_tarefas.at[i, "Responsável"] = str(e_resp)
                                df_tarefas.at[i, "Status"] = str(e_status)
                                df_tarefas.at[i, "Obs"] = str(e_obs)
                                
                                df_tarefas.to_csv(ARQUIVO_DADOS, index=False)
                                st.success("Registro atualizado com sucesso!")
                                st.rerun()

                st.markdown('</div>', unsafe_allow_html=True)
                st.divider()
    else:
        st.info("Nenhum atendimento cadastrado até o momento.")

# ABA 2: BUSCA RÁPIDA
with aba_busca:
    st.subheader("🔍 Pesquisa Rápida de Clientes")
    termo_busca = st.text_input("Digite o nome do cliente, telefone ou tipo de benefício:")
    
    if termo_busca and not df_tarefas.empty:
        resultado = df_tarefas[
            df_tarefas["Cliente"].str.contains(termo_busca, case=False, na=False) |
            df_tarefas["Telefone"].str.contains(termo_busca, case=False, na=False) |
            df_tarefas["Pretensão"].str.contains(termo_busca, case=False, na=False)
        ]
        st.write(f"Encontrados {len(resultado)} registro(s):")
        st.dataframe(resultado, use_container_width=True)
    else:
        st.info("Digite um termo para filtrar instantaneamente na base.")

# ABA 3: CALCULADORA DE PRAZOS PREVIDENCIÁRIOS
with aba_calc:
    st.subheader("🧮 Calculadora de Prazos Previdenciários")
    col_c1, col_c2 = st.columns(2)
    
    with col_c1:
        data_inicio = st.date_input("Data da Intimação / Notificação", date.today())
        dias_prazo = st.number_input("Quantidade de Dias do Prazo", min_value=1, value=30)
        tipo_prazo = st.radio("Tipo de Contagem", ["Dias Corridos (INSS / Recurso CRPS)", "Dias Úteis"])
        
    with col_c2:
        if tipo_prazo.startswith("Dias Corridos"):
            dt_final = data_inicio + timedelta(days=int(dias_prazo))
        else:
            # Cálculo aproximado de dias úteis
            dias_add = 0
            curr_date = data_inicio
            while dias_add < dias_prazo:
                curr_date += timedelta(days=1)
                if curr_date.weekday() < 5:
                    dias_add += 1
            dt_final = curr_date
            
        st.markdown(f"### 📅 Data Limite do Prazo:")
        st.success(f"**{dt_final.strftime('%d/%m/%Y')}**")

# ABA 4: EDITAR TABELA COMPLETA
with aba_editar_tabela:
    st.subheader("✏️ Edição Direta em Tabela (Modo Planilha)")
    st.write("Altere qualquer dado diretamente na tabela abaixo e clique em **Salvar Tabela**:")
    
    if not df_tarefas.empty:
        df_editado = st.data_editor(
            df_tarefas,
            num_rows="dynamic",
            use_container_width=True,
            key="editor_tabela"
        )
        
        if st.button("💾 Salvar Tabela Editada", type="primary"):
            df_editado.to_csv(ARQUIVO_DADOS, index=False)
            st.success("Todas as alterações na planilha foram salvas com sucesso!")
            st.rerun()
    else:
        st.info("Nenhum dado para editar.")

# ABA 5: RELATÓRIOS DETALHADOS EM PDF
with aba_relatorios:
    st.subheader("📊 Relatórios Gerenciais do Escritório LF (Exportação PDF)")
    
    if not df_tarefas.empty:
        tipo_relatorio = st.selectbox(
            "📋 Selecione o Relatório Desejado:",
            [
                "1. Relatório Geral (Todos os Registros)",
                "2. Relatório de Pendências (Status: Pendente)",
                "3. Relatório de Atrasados (Prazos Extrapolados)",
                "4. Relatório por Advogado Responsável",
                "5. Relatório por Origem do Contato (Origem dos Clientes)",
                "6. Relatório por Prioridade e Potencial"
            ]
        )
        
        st.divider()
        df_exportar = pd.DataFrame()
        titulo_pdf = "Relatório Gerencial"
        
        if tipo_relatorio.startswith("1."):
            st.markdown("### 🌐 Relatório Geral do Escritório")
            df_exportar = df_tarefas.copy()
            titulo_pdf = "Relatório Geral de Atendimentos"
            st.dataframe(df_exportar, use_container_width=True)
            
        elif tipo_relatorio.startswith("2."):
            st.markdown("### ⏳ Relatório de Atendimentos Pendentes")
            df_exportar = df_tarefas[df_tarefas["Status"] == "Pendente"]
            titulo_pdf = "Relatório de Atendimentos Pendentes"
            st.dataframe(df_exportar, use_container_width=True)
            
        elif tipo_relatorio.startswith("3."):
            st.markdown("### 🚨 Relatório de Prazos Extrapolados / Atrasados")
            df_exportar = df_tarefas[(df_tarefas["Data_Lembrete"] < hoje_str) & (df_tarefas["Status"] == "Pendente")]
            titulo_pdf = "Relatório de Prazos Extrapolados"
            if not df_exportar.empty:
                st.dataframe(df_exportar, use_container_width=True)
            else:
                st.success("Nenhum atendimento em atraso!")

        elif tipo_relatorio.startswith("4."):
            st.markdown("### 👨‍⚖️ Relatório por Advogado Responsável")
            adv_sel = st.selectbox("Escolha o Advogado:", ["Todos", "Luiz Fragoso", "Kelly Dayanne", "Ambos"])
            
            if adv_sel == "Todos":
                df_exportar = df_tarefas.copy()
            else:
                df_exportar = df_tarefas[df_tarefas["Responsável"] == adv_sel]
                
            titulo_pdf = f"Relatório por Advogado - {adv_sel}"
            st.bar_chart(df_exportar["Responsável"].value_counts())
            st.dataframe(df_exportar, use_container_width=True)

        elif tipo_relatorio.startswith("5."):
            st.markdown("### 📞 Relatório por Origem do Contato")
            df_exportar = df_tarefas.copy()
            titulo_pdf = "Relatório por Origem dos Clientes"
            st.bar_chart(df_exportar["Origem"].value_counts())
            st.dataframe(df_exportar, use_container_width=True)

        elif tipo_relatorio.startswith("6."):
            st.markdown("### 🎯 Relatório por Prioridade e Potencial Financeiro")
            c_pot, c_prio = st.columns(2)
            with c_pot:
                st.write("**Atendimentos por Potencial Financeiro**")
                st.bar_chart(df_tarefas["Potencial"].value_counts())
            with c_prio:
                st.write("**Atendimentos por Prioridade**")
                st.bar_chart(df_tarefas["Prioridade"].value_counts())
            df_exportar = df_tarefas.copy()
            titulo_pdf = "Relatório por Prioridade e Potencial"
            st.dataframe(df_exportar, use_container_width=True)

        # Botão para baixar em PDF
        if not df_exportar.empty:
            st.divider()
            pdf_bytes = gerar_pdf_relatorio(df_exportar, titulo_pdf)
            nome_arquivo_pdf = f"{titulo_pdf.replace(' ', '_').lower()}_{date.today().strftime('%Y_%m_%d')}.pdf"
            
            st.download_button(
                label=f"📄 Baixar Este Relatório em PDF ({len(df_exportar)} Registros)",
                data=pdf_bytes,
                file_name=nome_arquivo_pdf,
                mime="application/pdf",
            )
    else:
        st.info("Cadastre atendimentos para gerar relatórios.")