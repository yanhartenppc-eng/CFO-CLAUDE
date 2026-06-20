# CFO-Claude 📊

Sistema que **consolida planilhas operacionais** (vendas, compras, produção e
logística) em um **dashboard de indicadores** com visão de CFO.

Lê os dados direto do **Google Sheets**, normaliza tudo para um formato único e
calcula receita, custos, margem, ticket médio, rankings e evolução mensal.

> Já vem com **dados de exemplo**: dá para rodar e ver o painel funcionando
> antes mesmo de conectar suas planilhas reais.

---

## 🚀 Começar rápido (com dados de exemplo)

```bash
# 1. Instalar as dependências
pip install -r requirements.txt

# 2. Gerar os dados de exemplo
python scripts/generate_sample_data.py

# 3. Abrir o dashboard
streamlit run src/cfo/dashboard/app.py
```

O navegador abre em `http://localhost:8501` com o painel preenchido.

---

## 🔌 Conectar suas planilhas do Google Sheets

São 5 passos (só precisa fazer uma vez):

### 1. Criar as credenciais no Google Cloud
1. Acesse <https://console.cloud.google.com/> e crie (ou escolha) um projeto.
2. Ative a **Google Sheets API** (menu *APIs e serviços → Biblioteca*).
3. Crie uma **Conta de Serviço** (*APIs e serviços → Credenciais → Criar
   credenciais → Conta de serviço*).
4. Nessa conta, gere uma **chave JSON** e baixe o arquivo.

### 2. Guardar o arquivo de credenciais
Salve o JSON na raiz do projeto como `service_account.json`
(esse nome já está no `.gitignore`, então não vai parar no Git por engano).

### 3. Compartilhar as planilhas
Abra o JSON e copie o e-mail da conta de serviço (campo `client_email`, algo
como `cfo-claude@seu-projeto.iam.gserviceaccount.com`). **Compartilhe cada
planilha** com esse e-mail, com permissão de **Leitor**.

### 4. Apontar as planilhas em `config/sources.yaml`
```bash
cp config/sources.example.yaml config/sources.yaml
```
Edite o `config/sources.yaml` preenchendo o `spreadsheet_id` de cada domínio
(o `spreadsheet_id` é o trecho da URL entre `/d/` e `/edit`):

```
https://docs.google.com/spreadsheets/d/ESTE_TRECHO_É_O_ID/edit
```

### 5. Configurar o `.env`
```bash
cp .env.example .env
```
No `.env`, defina:
```
DATA_SOURCE=google
GOOGLE_CREDENTIALS_FILE=service_account.json
```

Pronto. Rode `streamlit run src/cfo/dashboard/app.py` e o painel passa a usar
seus dados reais.

---

## 📋 Formato esperado das planilhas

Cada domínio espera estas colunas. Os nomes na sua planilha podem ser
diferentes — basta mapeá-los em `config/sources.yaml` (seção `columns`).

| Domínio       | Colunas esperadas (interno)                                  |
|---------------|--------------------------------------------------------------|
| **vendas**    | `data`, `produto`, `cliente`, `quantidade`, `valor_total`    |
| **compras**   | `data`, `insumo`, `fornecedor`, `quantidade`, `valor_total`  |
| **producao**  | `data`, `produto`, `quantidade`, `custo_total`               |
| **logistica** | `data`, `origem`, `destino`, `peso_kg`, `custo_frete`        |

Datas podem estar em ISO (`2025-06-01`) ou no padrão brasileiro
(`01/06/2025`). Valores podem vir como `R$ 1.234,56` — o sistema interpreta os
dois formatos automaticamente.

---

## 🧱 Como funciona (arquitetura)

```
Planilhas (Google Sheets)
        │
        ▼
  Conector  ──────────►  lê os dados brutos        (src/cfo/connectors/)
        │
        ▼
  Ingestão  ──────────►  renomeia + tipa + valida  (src/cfo/ingestion.py)
        │
        ▼
  Métricas  ──────────►  KPIs, séries, rankings     (src/cfo/metrics.py)
        │
        ▼
  Dashboard ──────────►  painel Streamlit           (src/cfo/dashboard/app.py)
```

```
.
├── config/
│   └── sources.example.yaml   # modelo de configuração das planilhas
├── data/sample/               # CSVs de exemplo (gerados por script)
├── scripts/
│   └── generate_sample_data.py
├── src/cfo/
│   ├── config.py              # lê .env e sources.yaml; escolhe a fonte
│   ├── domains.py             # schema de cada domínio (o "contrato")
│   ├── ingestion.py           # normalização e validação
│   ├── metrics.py             # cálculo dos indicadores
│   ├── connectors/            # Google Sheets e dados de exemplo
│   └── dashboard/app.py       # o painel
└── tests/                     # testes (pytest)
```

---

## ➕ Adicionar um novo domínio (ex.: estoque, financeiro)

1. Em `src/cfo/domains.py`, adicione uma entrada em `DOMAINS` com as colunas,
   a coluna de data e a coluna de valor principal.
2. Em `config/sources.yaml`, aponte o `spreadsheet_id` e a aba.
3. (Opcional) Inclua o domínio no dashboard, se quiser cards/gráficos próprios.

O resto do pipeline (ingestão e métricas) já passa a considerar o novo domínio
automaticamente.

---

## 🧪 Testes

```bash
pytest
```

---

## 🔒 Segurança

- `service_account.json`, `.env` e `config/sources.yaml` estão no `.gitignore`
  e **não devem ser versionados**.
- O acesso ao Google é **somente leitura** (`spreadsheets.readonly`): o sistema
  nunca escreve nas suas planilhas.
