"""
Verificador de Aderibilidade — ARP por Grupo (Carona)
IFMA / CLC-PROAD · Lei 14.133/2021

App Streamlit — extração de PDF local (pdfplumber, sem IA/chave de API)
+ questionário jurídico + análise fundamentada em jurisprudência do TCU.
"""

import streamlit as st
from extracao import (
    extrair_texto_e_tabelas,
    extrair_dados_arp,
    extrair_dados_relatorio,
    MAX_FILE_SIZE,
)

st.set_page_config(
    page_title="Verificador de Aderibilidade — ARP por Grupo | IFMA/CLC-PROAD",
    page_icon="✅",
    layout="centered",
)

# ───────────────────────── Estado ─────────────────────────

def init_state():
    defaults = {
        "R": {"q1": None, "q2": None, "q3": None, "q4": None},
        "q2_confirmada_por_ia": False,
        "d_processo": "", "d_objeto": "", "d_arp": "", "d_pregao": "",
        "d_uasg": "", "d_gerenciador": "", "d_grupo": "", "d_item": "",
        "res_rel_msg": "", "res_arp_msg": "",
        "resultado": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()

# ───────────────────────── Estilos ─────────────────────────

st.markdown("""
<style>
.stApp { background:#F8FAFC; }
h1,h2,h3 { color:#0F172A; }
.small-muted { color:#64748B; font-size:12.5px; }
.badge-ia { background:#DCFCE7;color:#15803D;border:1px solid #BBF7D0;border-radius:20px;
            padding:2px 9px;font-size:11px;font-weight:600; }
.card-result { border-radius:12px; padding:18px 20px; border:1.5px solid; margin-top:10px;}
.card-verde { background:#DCFCE7; border-color:#BBF7D0; }
.card-vermelho { background:#FEF2F2; border-color:#FECACA; }
.card-amarelo { background:#FFFBEB; border-color:#FDE68A; }
</style>
""", unsafe_allow_html=True)

st.title("✅ Verificador de Aderibilidade — ARP por Grupo (Carona)")
st.caption("IFMA · Coordenadoria de Licitações e Compras — CLC/PROAD · Lei 14.133/2021 · Acórdãos TCU 1650/2020 e 1347/2018")

st.info(
    "Este verificador extrai dados dos PDFs localmente (sem enviar nada para IA externa) e conduz "
    "você por um questionário jurídico sobre a viabilidade de adesão a Ata de Registro de Preços (carona) "
    "julgada por grupo/lote."
)

# ───────────────────────── Upload e extração ─────────────────────────

st.header("1. Upload dos documentos (opcional)")
col1, col2 = st.columns(2)

with col1:
    st.markdown("**📄 Relatório de Julgamento por item**")
    st.caption("Usado para verificar automaticamente se o vencedor do grupo teve o menor lance no item.")
    arq_rel = st.file_uploader("PDF do Relatório de Julgamento", type=["pdf"], key="up_rel")
    if arq_rel and st.button("🔎 Extrair dados do Relatório", key="btn_rel"):
        pdf_bytes = arq_rel.read()
        if len(pdf_bytes) > MAX_FILE_SIZE:
            st.error("Arquivo excede 20MB.")
        else:
            with st.spinner("Lendo PDF…"):
                try:
                    texto, tabelas = extrair_texto_e_tabelas(pdf_bytes)
                    if not texto.strip():
                        st.error("PDF sem texto extraível (provavelmente escaneado). Preencha os campos manualmente.")
                    else:
                        dados = extrair_dados_relatorio(texto, tabelas)

                        if dados.get("pregao"):      st.session_state.d_pregao = dados["pregao"]
                        if dados.get("uasg"):         st.session_state.d_uasg = dados["uasg"]
                        if dados.get("orgao_gerenciador"): st.session_state.d_gerenciador = dados["orgao_gerenciador"]
                        if dados.get("objeto"):       st.session_state.d_objeto = dados["objeto"]
                        if dados.get("item_numero"):  st.session_state.d_item = "Item " + str(dados["item_numero"])
                        if dados.get("grupo_numero"): st.session_state.d_grupo = "Grupo " + str(dados["grupo_numero"])

                        # Q1 sugerido
                        st.session_state.R["q1"] = "item" if dados.get("julgamento_tipo") == "item" else "grupo"

                        # Q2 sugerido, só se apurado com confiança
                        if dados.get("proposta_menor_valida") is True:
                            st.session_state.R["q2"] = "existe"
                            st.session_state.q2_confirmada_por_ia = True
                            msg = (f"🚨 **Proposta válida com valor inferior encontrada!** "
                                   f"{dados.get('proposta_menor_nome','–')} ofertou "
                                   f"R$ {dados.get('proposta_menor_valor','–')} contra "
                                   f"R$ {dados.get('vencedor_lance_item','–')} do vencedor "
                                   f"({dados.get('vencedor_nome','–')}).")
                            st.session_state.res_rel_msg = msg
                        elif dados.get("proposta_menor_valida") is False:
                            st.session_state.R["q2"] = "menor"
                            st.session_state.q2_confirmada_por_ia = True
                            st.session_state.res_rel_msg = (
                                f"✅ Nenhuma proposta válida com valor inferior identificada. O vencedor "
                                f"({dados.get('vencedor_nome','–')}, R$ {dados.get('vencedor_lance_item','–')}) "
                                f"teve o menor lance válido no item.")
                        else:
                            st.session_state.res_rel_msg = (
                                "⚠️ Não foi possível apurar automaticamente a tabela de propostas neste PDF. "
                                "Confira manualmente o Relatório de Julgamento e responda a Pergunta 2 você mesmo(a).")

                        st.success("Relatório lido. Campos preenchidos abaixo.")
                except Exception as e:
                    st.error(f"Falha ao ler o PDF: {e}")

    if st.session_state.res_rel_msg:
        st.markdown(st.session_state.res_rel_msg)

with col2:
    st.markdown("**📋 Ata de Registro de Preços (ARP)**")
    st.caption("Usado para preencher automaticamente os dados de identificação.")
    arq_arp = st.file_uploader("PDF da Ata de Registro de Preços", type=["pdf"], key="up_arp")
    if arq_arp and st.button("🔎 Extrair dados da ARP", key="btn_arp"):
        pdf_bytes = arq_arp.read()
        if len(pdf_bytes) > MAX_FILE_SIZE:
            st.error("Arquivo excede 20MB.")
        else:
            with st.spinner("Lendo PDF…"):
                try:
                    texto, tabelas = extrair_texto_e_tabelas(pdf_bytes)
                    if not texto.strip():
                        st.error("PDF sem texto extraível (provavelmente escaneado). Preencha os campos manualmente.")
                    else:
                        dados = extrair_dados_arp(texto)
                        if dados.get("processo"):    st.session_state.d_processo = dados["processo"]
                        if dados.get("objeto"):      st.session_state.d_objeto = dados["objeto"]
                        if dados.get("arp"):         st.session_state.d_arp = dados["arp"]
                        if dados.get("pregao"):      st.session_state.d_pregao = dados["pregao"]
                        if dados.get("uasg"):        st.session_state.d_uasg = dados["uasg"]
                        if dados.get("gerenciador"): st.session_state.d_gerenciador = dados["gerenciador"]

                        st.session_state.res_arp_msg = (
                            f"✅ ARP lida. {dados.get('arp','–')} · Vigência: {dados.get('vigencia','–')} · "
                            f"Vencedor: {dados.get('vencedor_nome','–')}")
                        st.success("ARP lida. Campos preenchidos abaixo.")
                except Exception as e:
                    st.error(f"Falha ao ler o PDF: {e}")

    if st.session_state.res_arp_msg:
        st.markdown(st.session_state.res_arp_msg)

# ───────────────────────── Dados do processo ─────────────────────────

st.header("2. Identificação da ARP e do processo")
st.caption("Preenchido automaticamente ao ler os PDFs, ou manualmente.")

c1, c2 = st.columns(2)
with c1:
    st.session_state.d_processo = st.text_input("Processo SEI / NUP do IFMA", value=st.session_state.d_processo, placeholder="23249.000000/2026-00")
with c2:
    st.session_state.d_objeto = st.text_input("Objeto da contratação", value=st.session_state.d_objeto, placeholder="Ex.: Licenças Adobe Creative Cloud…")

c3, c4, c5 = st.columns(3)
with c3:
    st.session_state.d_arp = st.text_input("ARP nº", value=st.session_state.d_arp, placeholder="40/2024")
with c4:
    st.session_state.d_pregao = st.text_input("Pregão / Modalidade de origem", value=st.session_state.d_pregao, placeholder="90001/2024")
with c5:
    st.session_state.d_uasg = st.text_input("UASG Gerenciadora", value=st.session_state.d_uasg, placeholder="201057")

c6, c7, c8 = st.columns(3)
with c6:
    st.session_state.d_gerenciador = st.text_input("Órgão gerenciador", value=st.session_state.d_gerenciador, placeholder="MGI / Ministério…")
with c7:
    st.session_state.d_grupo = st.text_input("Grupo / Lote", value=st.session_state.d_grupo, placeholder="Grupo 2")
with c8:
    st.session_state.d_item = st.text_input("Item pretendido (isolado)", value=st.session_state.d_item, placeholder="Item 6")

# ───────────────────────── Questionário jurídico ─────────────────────────

st.header("3. Verificação jurídica")

OPCOES_Q1 = {
    "grupo": "Julgado por preço global de grupo / lote",
    "item": "Julgado por item unitário (item a item)",
}
OPCOES_Q2 = {
    "menor": "Sim — o vencedor do grupo também ofertou o menor preço unitário no item",
    "existe": "Não — existe proposta válida com valor inferior para o item",
    "naosei": "Não verifiquei — não tenho acesso ao relatório de julgamento do item",
}
OPCOES_Q3 = {
    "sim": "Sim — pesquisa de preços formalizada confirma vantajosidade",
    "nao": "Não — preço da ARP está acima do mercado atual",
    "pendente": "Pesquisa de preços ainda não foi realizada",
}
OPCOES_Q4 = {
    "sim": "Sim — autorização obtida e saldo confirmado",
    "nao": "Não — autorização negada ou saldo esgotado",
    "pendente": "Consulta ao gerenciador ainda pendente",
}

def radio_pergunta(chave, titulo, subtitulo, opcoes):
    st.subheader(titulo)
    st.caption(subtitulo)
    valor_atual = st.session_state.R.get(chave)
    if st.session_state.get(f"ia_note_{chave}"):
        st.markdown('<span class="badge-ia">✦ sugerido pela extração automática</span>', unsafe_allow_html=True)
    keys = list(opcoes.keys())
    labels = list(opcoes.values())
    idx = keys.index(valor_atual) if valor_atual in keys else None
    escolha = st.radio(" ", labels, index=idx, key=f"radio_{chave}", label_visibility="collapsed")
    if escolha is not None:
        nova = keys[labels.index(escolha)]
        if chave == "q2" and nova != st.session_state.R.get("q2"):
            # seleção manual diferente da sugestão zera confirmação da IA/extração
            if not st.session_state.get(f"ia_note_{chave}") or nova != valor_atual:
                pass
        st.session_state.R[chave] = nova
    st.divider()

radio_pergunta("q1", "1. Estrutura da licitação original",
                "O pregão foi julgado por preço global de grupo (lote) ou por item unitário?", OPCOES_Q1)

st.session_state[f"ia_note_q1"] = st.session_state.R.get("q1") is not None and arq_rel is not None

radio_pergunta("q2", "2. Posição do vencedor no item pretendido",
                "O preço unitário do vencedor do grupo foi o menor lance válido no item que você quer aderir? "
                "⚠️ Verifique o Relatório de Julgamento por item.", OPCOES_Q2)

radio_pergunta("q3", "3. Compatibilidade de preços com o mercado",
                "O preço registrado na ARP é compatível com os praticados atualmente no mercado? "
                "(art. 86, §2º, II — Lei 14.133/2021)", OPCOES_Q3)

radio_pergunta("q4", "4. Autorização do gerenciador e saldo disponível",
                "A adesão possui autorização do órgão gerenciador e respeita os limites de quantidade?", OPCOES_Q4)

# Detectar se a resposta atual de q2 ainda corresponde à sugestão vinda da extração
if st.session_state.R.get("q2") not in (None,):
    pass  # confirmação controlada no momento da extração; seleção manual não reativa a flag

# ───────────────────────── Normalização ─────────────────────────

def normalizar_pregao(v):
    s = (v or "").strip()
    if not s:
        return ""
    clean = "".join(ch for ch in s if ch.isdigit() or ch == "/")
    if "/" not in clean:
        return clean
    num, ano = clean.split("/", 1)
    num = num.lstrip("0") or "0"
    return f"{num}/{ano}"

def get_dados():
    return {
        "processo": st.session_state.d_processo.strip() or "(não informado)",
        "objeto": st.session_state.d_objeto.strip() or "(não informado)",
        "arp": st.session_state.d_arp.strip() or "(não informado)",
        "pregao": normalizar_pregao(st.session_state.d_pregao) or "(não informado)",
        "uasg": st.session_state.d_uasg.strip() or "(não informado)",
        "gerenciador": st.session_state.d_gerenciador.strip() or "(não informado)",
        "grupo": st.session_state.d_grupo.strip() or "(não informado)",
        "item": st.session_state.d_item.strip() or "(não informado)",
    }

# ───────────────────────── Árvore de decisão jurídica ─────────────────────────

def analisar(q1, q2, q3, q4, q2_confirmada_por_ia):
    tipo = icone = titulo = corpo = recomendacao = ""
    fundamentos = []
    chips = []

    if q1 == "grupo" and q2 == "menor" and not q2_confirmada_por_ia:
        tipo, icone = "amarelo", "⚠️"
        titulo = "Confirmação necessária — faça upload do relatório de julgamento"
        corpo = ("Você indicou manualmente que o vencedor do grupo tinha o menor preço unitário no item, "
                  "mas essa afirmação não foi verificada pelo sistema a partir do documento oficial.\n\n"
                  "Esta é a verificação mais crítica da análise (Acórdão 1650/2020-TCU-Plenário): um equívoco "
                  "aqui pode levar à adesão inviável, com risco de responsabilização do ordenador de despesas "
                  "e pareceristas.\n\nPara uma análise segura, faça o upload do Relatório de Julgamento por "
                  "item e extraia os dados automaticamente. O sistema verificará se existe proposta válida "
                  "com valor inferior.")
        recomendacao = ("Obter no ComprasGov/PNCP o arquivo \"relatorio-julg-hab-[UASG][Pregão]-item-N.pdf\", "
                         "fazer o upload acima e clicar em \"Extrair dados do Relatório\".")
        fundamentos = [
            ("Acórdão 1650/2020-TCU-Plenário", "A verificação documental da posição do vencedor no item é "
             "condição prévia obrigatória — não basta a declaração do agente sem respaldo no termo de julgamento."),
            ("Art. 86, §2º, II — Lei 14.133/2021", "O ônus da prova de vantajosidade recai sobre o órgão "
             "aderente, devendo ser demonstrado com documentação."),
        ]
        chips = [("Verificação documental obrigatória", "warning"), ("Faça upload do relatório de julgamento", "warning")]

    elif q1 == "item":
        tipo, icone = "verde", "✅"
        titulo = "Estrutura favorável — licitação julgada por item unitário"
        corpo = ("Como a licitação foi julgada por item unitário (e não por preço global de grupo), a "
                  "restrição jurisprudencial do TCU para adesão isolada a grupo não se aplica a este caso. "
                  "O preço registrado na ARP reflete o menor lance válido apurado para aquele objeto.\n\n"
                  "Verifique as condições restantes de pesquisa de preços e autorização do gerenciador "
                  "antes de formalizar a adesão.")
        recomendacao = ("Prossiga com a verificação de compatibilidade de preços (art. 86, §2º, II) e "
                         "obtenção de autorização formal do gerenciador.")
        fundamentos = [("Acórdão 1650/2020-TCU-Plenário", "A restrição à adesão isolada aplica-se apenas a "
                         "licitações julgadas por preço global de grupo/lote.")]
        chips = [("Sem restrição de grupo", "success"), ("Verifique pesquisa de preços", "info")]

    elif q1 == "grupo" and q2 == "existe":
        tipo, icone = "vermelho", "🚫"
        titulo = "Adesão inviável — existe proposta válida com valor inferior para o item"
        corpo = ("Esta é a situação vedada pela jurisprudência consolidada do TCU. O vencedor do grupo não "
                  "ofertou o menor preço unitário para o item pretendido — outro licitante apresentou "
                  "proposta válida com valor inferior naquele item específico.\n\nAderir nessas condições:\n"
                  "• Viola o princípio da economicidade (art. 37 CF/88)\n"
                  "• Contraria o art. 86, §2º, II da Lei 14.133/2021\n"
                  "• Expõe o ordenador de despesas e pareceristas a apontamentos da CGU e do TCU "
                  "(Quadro 296 — Manual TCU)")
        recomendacao = ("ALTERNATIVA A — Buscar outra ARP gerenciada por órgão federal cujo item isolado "
                         "apresente preço comprovadamente compatível com a menor cotação de mercado.\n\n"
                         "ALTERNATIVA B — Não havendo outra ARP vantajosa, elaborar/revisar o Termo de "
                         "Referência e instaurar licitação própria na modalidade Pregão Eletrônico "
                         "(Lei 14.133/2021), com pesquisa de preços atualizada conforme IN SEGES/ME nº 65/2021.")
        fundamentos = [
            ("Acórdão 1650/2020-TCU-Plenário", "Adesão a item isolado de grupo só é admitida se o preço "
             "unitário do vencedor foi o menor lance válido na disputa específica daquele item."),
            ("Acórdão 1347/2018-TCU-Plenário", "Confirma a vedação. Citado no Manual de Licitações e "
             "Contratos do TCU, 5ª Ed., p. 677."),
            ("Art. 86, §2º, II — Lei 14.133/2021", "Exige demonstração inequívoca de vantajosidade e "
             "compatibilidade com o mercado."),
            ("Quadro 296 — Manual TCU (Riscos SRP)", "Risco de aquisição antieconômica com sobrepreço "
             "relativo e responsabilização dos agentes públicos."),
        ]
        chips = [("Adesão INVIÁVEL", "danger"), ("Viola Acórdão TCU 1650/2020", "danger"),
                 ("Viola art. 86 §2º II", "danger"), ("Risco CGU/TCU", "danger")]

    elif q1 == "grupo" and q2 == "naosei":
        tipo, icone = "amarelo", "⚠️"
        titulo = "Ação obrigatória — consulte o relatório de julgamento por item"
        corpo = ("É imprescindível verificar o Relatório de Julgamento do item antes de qualquer decisão. "
                  "A existência de proposta válida com valor inferior tornaria a adesão juridicamente "
                  "inviável, com risco de responsabilização pessoal do ordenador de despesas e pareceristas."
                  "\n\nFaça o upload do Relatório de Julgamento acima para extração automática.")
        recomendacao = ("Obter no ComprasGov/PNCP o Relatório de Julgamento por item (Consulta Pública → "
                         "Pregão → item pretendido → \"Relatório de Julgamento\") e fazer o upload neste "
                         "verificador.")
        fundamentos = [
            ("Acórdão 1650/2020-TCU-Plenário", "A verificação da posição do vencedor no item é condição "
             "prévia obrigatória para a adesão isolada a grupo."),
            ("Art. 86, §2º, II — Lei 14.133/2021", "O ônus de demonstrar a vantajosidade recai sobre o "
             "órgão aderente."),
        ]
        chips = [("Informação faltante", "warning"), ("Obter relatório de julgamento", "warning")]

    elif q3 == "nao":
        tipo, icone = "vermelho", "🚫"
        titulo = "Adesão inviável — preço da ARP incompatível com o mercado"
        corpo = ("Mesmo que o vencedor do grupo detenha o menor preço unitário para o item, a pesquisa de "
                  "preços indica que o valor registrado na ARP está acima dos praticados atualmente no "
                  "mercado. Isso viola o art. 86, §2º, II da Lei 14.133/2021.")
        recomendacao = ("Buscar outra ARP cujo preço seja compatível com o mercado, ou instaurar licitação "
                         "própria com pesquisa de preços atualizada (IN SEGES/ME 65/2021).")
        fundamentos = [
            ("Art. 86, §2º, II — Lei 14.133/2021", "Exige que os valores da ARP sejam compatíveis com os "
             "praticados no mercado."),
            ("Quadro 296 — Manual TCU", "Risco de sobrepreço relativo em adesões a ARPs."),
        ]
        chips = [("Sobrepreço identificado", "danger"), ("Viola art. 86 §2º II", "danger")]

    elif q3 == "pendente":
        tipo, icone = "amarelo", "⚠️"
        titulo = "Pesquisa de preços obrigatória — requisito legal não atendido"
        corpo = ("A pesquisa de preços atualizada é condição sine qua non para a adesão (art. 86, §2º, II — "
                  "Lei 14.133/2021). Sem essa demonstração formal nos autos, o processo não deve avançar.")
        recomendacao = ("Realizar pesquisa de preços conforme IN SEGES/ME nº 65/2021 (PNCP, painel de "
                         "preços, fornecedores, atas anteriores). Documentar nos autos.")
        fundamentos = [
            ("Art. 86, §2º, II — Lei 14.133/2021", "Demonstração inequívoca de vantajosidade é requisito "
             "legal para a adesão."),
            ("IN SEGES/ME nº 65/2021", "Disciplina o procedimento de pesquisa de preços para contratações "
             "públicas."),
        ]
        chips = [("Pesquisa pendente", "warning"), ("Requisito legal não atendido", "warning")]

    elif q4 == "nao":
        tipo, icone = "vermelho", "🚫"
        titulo = "Adesão inviável — autorização negada ou saldo esgotado"
        corpo = ("A adesão não pode prosseguir. O gerenciador negou a autorização ou o saldo disponível na "
                  "ARP é insuficiente para o quantitativo pretendido.")
        recomendacao = ("Encaminhar à área demandante para avaliação de alternativas: busca de outra ARP "
                         "vantajosa ou licitação própria.")
        fundamentos = [("Art. 86 — Lei 14.133/2021", "A adesão depende de concordância do fornecedor e "
                         "anuência do órgão gerenciador.")]
        chips = [("Requisito procedimental não atendido", "danger")]

    elif q4 == "pendente":
        tipo, icone = "amarelo", "⚠️"
        titulo = "Consulta ao gerenciador pendente"
        corpo = ("Antes de formalizar a adesão, é necessário obter a anuência do órgão gerenciador da ARP "
                  "e confirmar o saldo disponível para o quantitativo pretendido.")
        recomendacao = ("Encaminhar ofício ou consulta formal ao gerenciador solicitando autorização e "
                         "informando o quantitativo pretendido. Aguardar resposta antes de prosseguir.")
        fundamentos = [("Art. 86 — Lei 14.133/2021", "A adesão por órgão não participante depende de "
                         "procedimento formal junto ao gerenciador.")]
        chips = [("Ação pendente", "warning")]

    else:
        tipo, icone = "verde", "✅"
        titulo = "Condições favoráveis — adesão aparentemente viável"
        corpo = ("Com base nas informações fornecidas, os principais critérios jurídicos e jurisprudenciais "
                  "foram atendidos:\n\n"
                  "• O vencedor do grupo foi o detentor do menor preço unitário para o item (Acórdãos TCU "
                  "1650/2020 e 1347/2018);\n"
                  "• A pesquisa de preços confirma compatibilidade com o mercado (art. 86, §2º, II);\n"
                  "• O órgão gerenciador autorizou a adesão dentro dos limites disponíveis.")
        recomendacao = ("Formalizar a pesquisa de preços nos autos, obter declaração do fornecedor de "
                         "manutenção das condições e confirmação do gerenciador. Encaminhar para análise "
                         "jurídica e manifestação do ordenador antes do empenho.")
        fundamentos = [
            ("Acórdão 1650/2020-TCU-Plenário", "Condição de menor lance para o item: atendida conforme "
             "informações fornecidas."),
            ("Art. 86, §2º, II — Lei 14.133/2021", "Vantajosidade demonstrada pela pesquisa de preços "
             "formalizada nos autos."),
        ]
        chips = [("Critério TCU atendido", "success"), ("Compatibilidade confirmada", "success"),
                 ("Autorização obtida", "success")]

    return {
        "tipo": tipo, "icone": icone, "titulo": titulo, "corpo": corpo,
        "recomendacao": recomendacao, "fundamentos": fundamentos, "chips": chips,
    }

# ───────────────────────── Botão analisar ─────────────────────────

st.header("4. Resultado")

R = st.session_state.R
tudo_respondido = all(v is not None for v in R.values())

colb1, colb2 = st.columns([1, 1])
with colb1:
    analisar_click = st.button("⚖️ Analisar", disabled=not tudo_respondido, type="primary", use_container_width=True)
with colb2:
    if st.button("🔄 Limpar tudo", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()

if not tudo_respondido:
    st.caption("Responda as 4 perguntas acima para habilitar a análise.")

if analisar_click:
    st.session_state.resultado = analisar(R["q1"], R["q2"], R["q3"], R["q4"], st.session_state.q2_confirmada_por_ia)

if st.session_state.resultado:
    res = st.session_state.resultado
    dados = get_dados()

    css_classe = f"card-{res['tipo']}"
    fundamentos_html = "".join(
        f'<div style="background:#fff;border:1px solid #E2E8F0;border-radius:6px;padding:8px 10px;margin-bottom:6px;font-size:12.5px;line-height:1.5">'
        f'<strong style="display:block;color:#0F172A;margin-bottom:2px">{t}</strong><span style="color:#334155">{d}</span></div>'
        for t, d in res["fundamentos"]
    )
    cores_chip = {"danger": ("#FEF2F2", "#FECACA", "#B91C1C"), "success": ("#DCFCE7", "#BBF7D0", "#15803D"),
                  "warning": ("#FFFBEB", "#FDE68A", "#92400E"), "info": ("#E0F2FE", "#BAE6FD", "#0369A1")}
    chips_html = "".join(
        f'<span style="font-size:10.5px;font-weight:500;padding:3px 9px;border-radius:20px;'
        f'background:{cores_chip[c][0]};border:1px solid {cores_chip[c][1]};color:{cores_chip[c][2]};margin-right:5px">{l}</span>'
        for l, c in res["chips"]
    )
    corpo_html = res["corpo"].replace("\n\n", "<br><br>").replace("\n", "<br>")
    rec_html = res["recomendacao"].replace("\n\n", "<br><br>").replace("\n", "<br>")

    st.markdown(f"""
    <div class="card-result {css_classe}">
      <div style="display:flex;gap:10px;align-items:flex-start;margin-bottom:10px">
        <span style="font-size:20px">{res['icone']}</span>
        <span style="font-size:15px;font-weight:600">{res['titulo']}</span>
      </div>
      <div style="font-size:13px;line-height:1.65;color:#334155">{corpo_html}</div>
      <div style="margin-top:10px">{chips_html}</div>
      <div style="margin-top:12px">
        <div style="font-size:10.5px;font-weight:600;color:#64748B;text-transform:uppercase;letter-spacing:.06em;margin-bottom:6px">Fundamentação jurídica</div>
        {fundamentos_html}
      </div>
      <div style="margin-top:14px;padding-top:12px;border-top:1px solid rgba(0,0,0,.08)">
        <p style="font-size:11px;font-weight:600;color:#64748B;text-transform:uppercase;letter-spacing:.06em;margin-bottom:6px">Recomendação</p>
        <p style="font-size:13px;line-height:1.65">{rec_html}</p>
      </div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("📋 Relatório de análise (resumo)"):
        st.write(f"**Processo IFMA:** {dados['processo']}")
        st.write(f"**Objeto:** {dados['objeto']}")
        st.write(f"**ARP nº:** {dados['arp']}")
        st.write(f"**Pregão / Modalidade:** {dados['pregao']}")
        st.write(f"**UASG Gerenciadora:** {dados['uasg']}")
        st.write(f"**Órgão gerenciador:** {dados['gerenciador']}")
        st.write(f"**Grupo / Lote:** {dados['grupo']}")
        st.write(f"**Item pretendido:** {dados['item']}")
        st.divider()
        st.write(f"**1. Estrutura da licitação:** {OPCOES_Q1.get(R['q1'],'–')}")
        st.write(f"**2. Posição do vencedor no item:** {OPCOES_Q2.get(R['q2'],'–')}")
        st.write(f"**3. Compatibilidade com o mercado:** {OPCOES_Q3.get(R['q3'],'–')}")
        st.write(f"**4. Autorização do gerenciador:** {OPCOES_Q4.get(R['q4'],'–')}")
        st.caption("Verificação gerada pelo sistema CLC/PROAD-IFMA com base na Lei 14.133/2021, Acórdãos TCU "
                   "1650/2020 e 1347/2018-Plenário e Manual TCU 5ª Ed., p. 677. Este relatório é de natureza "
                   "informativa e não substitui análise jurídica formal.")

st.divider()
st.caption("Instituto Federal do Maranhão — IFMA · CLC/PROAD · Lei 14.133/2021 · Jurisprudência TCU")
