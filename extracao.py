"""
Extração de dados de PDFs de licitação (Ata de Registro de Preços e
Relatório de Julgamento por Item) usando pdfplumber, sem depender de IA.

Mesma lógica usada na versão Flask/Render, adaptada para uso direto
dentro do app Streamlit.
"""

import re
import io
import unicodedata
import pdfplumber

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB
CNPJ_RE = r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}"
PROCESSO_RE = r"\d{4,5}\.\d{6}[\./]\d{4}-\d{2}"


def normalizar(txt):
    if not txt:
        return ""
    nfkd = unicodedata.normalize("NFKD", txt)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower()


def extrair_texto_e_tabelas(pdf_bytes):
    texto_completo = []
    tabelas = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            t = page.extract_text() or ""
            texto_completo.append(t)
            for tb in page.extract_tables():
                if tb and len(tb) > 1:
                    tabelas.append(tb)
    return "\n".join(texto_completo), tabelas


def buscar(padrao, texto, grupo=1, flags=re.IGNORECASE):
    m = re.search(padrao, texto, flags)
    if m:
        try:
            return m.group(grupo).strip()
        except IndexError:
            return m.group(0).strip()
    return None


def parse_valor_brl(s):
    if s is None:
        return None
    s = str(s).strip()
    s = re.sub(r"[^\d,.\-]", "", s)
    if not s:
        return None
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return round(float(s), 2)
    except ValueError:
        return None


def extrair_dados_arp(texto):
    dados = {
        "processo": buscar(r"processo\s*(?:administrativo)?\s*n?[º°o]?\.?\s*:?\s*(" + PROCESSO_RE + r")", texto),
        "arp": buscar(r"ata\s+de\s+registro\s+de\s+pre[çc]os\s*n?[º°o]?\.?\s*:?\s*(\d+\s*/\s*\d{4})", texto),
        "pregao": buscar(r"preg[ãa]o\s*(?:eletr[ôo]nico)?\s*(?:srp)?\s*n?[º°o]?\.?\s*:?\s*(\d+\s*/\s*\d{4})", texto),
        "uasg": buscar(r"uasg\s*[:\-]?\s*(\d{5,6})", texto),
        "gerenciador": buscar(r"[óo]rg[ãa]o\s+gerenciador\s*[:\-]?\s*([^\n]{5,120})", texto),
        "vencedor_nome": buscar(r"(?:contratad[ao]|fornecedor|detentor[a]?\s+da\s+ata)\s*[:\-]?\s*([^\n]{5,120})", texto),
        "vencedor_cnpj": buscar(CNPJ_RE, texto, grupo=0),
        "vigencia": buscar(r"vig[êe]ncia[^\n]{0,60}?(\d{2}/\d{2}/\d{4}[^\n]{0,40}?\d{2}/\d{2}/\d{4})", texto)
                    or buscar(r"vig[êe]ncia[^\n]{0,80}", texto),
        "objeto": buscar(r"objeto\s*[:\-]?\s*([^\n]{10,300})", texto),
    }
    dados["observacoes"] = ("Dados extraídos automaticamente por regex (pdfplumber). "
                             "Confira todos os campos antes de prosseguir — sem verificação por IA.")
    return dados


def linha_e_proposta(row):
    if not row:
        return None
    cols = [c.strip() if c else "" for c in row]
    fornecedor = None
    valor = None
    situacao = ""
    for c in cols:
        if re.search(CNPJ_RE, c) or (len(c) > 8 and not re.search(r"\d{1,3}([.,]\d{3})*[.,]\d{2}", c) and valor is None and fornecedor is None):
            if not fornecedor and len(c) > 3:
                fornecedor = c
        v = parse_valor_brl(c)
        if v is not None and v > 0:
            if valor is None or v > valor:
                valor = v
        cn = normalizar(c)
        if any(p in cn for p in ["adjudicad", "desclassific", "declin", "aceit", "habilitad", "recusad"]):
            situacao = c
    if fornecedor and valor:
        return {"fornecedor": fornecedor, "valor_unitario": valor, "situacao": situacao or "não informado"}
    return None


def extrair_dados_relatorio(texto, tabelas):
    dados = {
        "pregao": buscar(r"preg[ãa]o\s*(?:eletr[ôo]nico)?\s*n?[º°o]?\.?\s*:?\s*(\d+\s*/\s*\d{4})", texto),
        "uasg": buscar(r"uasg\s*[:\-]?\s*(\d{5,6})", texto),
        "orgao_gerenciador": buscar(r"[óo]rg[ãa]o\s+gerenciador\s*[:\-]?\s*([^\n]{5,120})", texto),
        "objeto": buscar(r"objeto\s*[:\-]?\s*([^\n]{10,300})", texto),
        "item_numero": buscar(r"item\s*n?[º°o]?\.?\s*[:\-]?\s*(\d+)", texto),
        "item_descricao": buscar(r"item\s*\d+\s*[-–—]\s*([^\n]{5,200})", texto),
        "grupo_numero": buscar(r"grupo\s*(\d+)", texto),
    }

    dados["julgamento_tipo"] = "grupo" if re.search(
        r"pre[çc]o\s+global|adjudica[çc][ãa]o\s+(?:por|em)\s+grupo", texto, re.IGNORECASE
    ) else "item"

    propostas = []
    for tb in tabelas:
        for row in tb[1:]:
            p = linha_e_proposta(row)
            if p:
                propostas.append(p)
    dados["todas_propostas"] = propostas

    vencedor = None
    for p in propostas:
        if "adjudicad" in normalizar(p["situacao"]) and "des" not in normalizar(p["situacao"])[:15]:
            vencedor = p
            break
    if not vencedor and propostas:
        validas = [p for p in propostas if "desclassific" not in normalizar(p["situacao"])]
        if validas:
            vencedor = min(validas, key=lambda x: x["valor_unitario"])

    if vencedor:
        dados["vencedor_nome"] = vencedor["fornecedor"]
        dados["vencedor_lance_item"] = vencedor["valor_unitario"]
        validas_menores = [
            p for p in propostas
            if p is not vencedor
            and "desclassific" not in normalizar(p["situacao"])
            and p["valor_unitario"] < vencedor["valor_unitario"]
        ]
        if validas_menores:
            menor = min(validas_menores, key=lambda x: x["valor_unitario"])
            dados["proposta_menor_valida"] = True
            dados["proposta_menor_nome"] = menor["fornecedor"]
            dados["proposta_menor_valor"] = menor["valor_unitario"]
            dados["proposta_menor_situacao"] = menor["situacao"]
        else:
            dados["proposta_menor_valida"] = False
    else:
        dados["proposta_menor_valida"] = None

    dados["observacoes"] = ("Dados extraídos automaticamente por regex/tabela (pdfplumber), sem verificação por IA. "
                             "Confira a tabela de propostas — layouts de PDF variados podem exigir ajuste manual.")
    return dados
