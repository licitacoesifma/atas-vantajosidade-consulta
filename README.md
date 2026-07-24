# Verificador de Aderibilidade — ARP por Grupo (Carona)

App Streamlit — IFMA / CLC-PROAD · Lei 14.133/2021

Extrai dados de PDFs (Ata de Registro de Preços e Relatório de Julgamento por
Item) localmente com `pdfplumber` e conduz o usuário por um questionário
jurídico para avaliar a viabilidade de adesão a ARP (carona) julgada por
grupo/lote, com fundamentação em jurisprudência do TCU.

Sem chave de API, sem servidor separado — tudo roda em um único app Python.

## Arquivos

- `streamlit_app.py` — app principal (interface + questionário + análise jurídica)
- `extracao.py` — funções de extração de PDF com pdfplumber
- `requirements.txt` — dependências

## Publicar no GitHub

```bash
cd streamlit-app
git init
git add .
git commit -m "Verificador de Aderibilidade ARP - versão Streamlit"
git branch -M main
git remote add origin https://github.com/SEU-USUARIO/verificador-arp-streamlit.git
git push -u origin main
```

(Ou, se preferir sem linha de comando: crie o repositório em github.com/new,
nome `verificador-arp-streamlit`, marque **Public**, e arraste os 3 arquivos
para dentro pelo botão "uploading an existing file".)

## Publicar no Streamlit Community Cloud (grátis)

1. Acesse [share.streamlit.io](https://share.streamlit.io) e entre com sua conta GitHub.
2. Clique em **"Create app"** → **"Deploy a public app from GitHub"**.
3. Selecione:
   - **Repository:** `SEU-USUARIO/verificador-arp-streamlit`
   - **Branch:** `main`
   - **Main file path:** `streamlit_app.py`
4. Clique **Deploy**. Em 1-2 minutos o app fica no ar em uma URL tipo:
   `https://SEU-USUARIO-verificador-arp-streamlit.streamlit.app`

Qualquer atualização que você fizer no repositório GitHub (`git push`) atualiza
o app automaticamente — não precisa reimplantar manualmente.

## Rodar localmente antes de publicar

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Abre em `http://localhost:8501`.

## Limitações conhecidas

- **PDF escaneado (imagem)**: `pdfplumber` não lê texto de imagem — precisaria
  de OCR. Se os documentos costumam vir escaneados, me avise que dá pra
  adicionar (`pytesseract`).
- **Layout fora do padrão ComprasGov/PNCP**: os regex foram calibrados nos
  formatos mais comuns. Documentos com formatação atípica podem não
  preencher todos os campos automaticamente — nesse caso, complete manualmente
  (o app permite editar todos os campos e responder o questionário na mão).
- **Comparação de lances (Pergunta 2)**: só é confirmada automaticamente
  quando o Relatório de Julgamento tem uma tabela com linhas de grade
  detectável pelo pdfplumber. Caso contrário, responda manualmente com base
  na leitura do relatório.
