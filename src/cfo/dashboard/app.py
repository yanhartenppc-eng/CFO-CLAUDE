"""Dashboard CFO — consolida vendas, compras, produção e logística.

Execução (a partir da raiz do projeto):
    streamlit run src/cfo/dashboard/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Garante que o pacote "cfo" (em src/) seja importável ao rodar via Streamlit.
SRC = Path(__file__).resolve().parents[2]
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from cfo.config import load_settings  # noqa: E402
from cfo.ingestion import load_all  # noqa: E402
from cfo.metrics import kpis, monthly_series, top_n  # noqa: E402

st.set_page_config(page_title="CFO-Claude", page_icon="📊", layout="wide")


def brl(valor: float) -> str:
    """Formata em reais no padrão brasileiro: R$ 1.234,56."""
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@st.cache_data(ttl=600, show_spinner="Carregando dados...")
def carregar() -> dict[str, pd.DataFrame]:
    return load_all()


def filtrar_periodo(
    data: dict[str, pd.DataFrame], inicio: pd.Timestamp, fim: pd.Timestamp
) -> dict[str, pd.DataFrame]:
    from cfo.domains import get_domain

    recorte: dict[str, pd.DataFrame] = {}
    for nome, df in data.items():
        campo = get_domain(nome).date_field
        if df.empty or campo not in df:
            recorte[nome] = df
            continue
        mask = (df[campo] >= inicio) & (df[campo] <= fim)
        recorte[nome] = df.loc[mask].reset_index(drop=True)
    return recorte


def intervalo_datas(data: dict[str, pd.DataFrame]) -> tuple[pd.Timestamp, pd.Timestamp]:
    from cfo.domains import get_domain

    datas: list[pd.Timestamp] = []
    for nome, df in data.items():
        campo = get_domain(nome).date_field
        if not df.empty and campo in df:
            datas.extend([df[campo].min(), df[campo].max()])
    datas = [d for d in datas if pd.notna(d)]
    if not datas:
        hoje = pd.Timestamp.today().normalize()
        return hoje - pd.Timedelta(days=365), hoje
    return min(datas), max(datas)


# ---------------------------------------------------------------------------
# Carregamento e cabeçalho
# ---------------------------------------------------------------------------
settings = load_settings()
dados = carregar()

st.title("📊 CFO-Claude — Painel Operacional")

origem = "Dados de exemplo" if settings.use_sample else "Google Sheets"
st.caption(f"Fonte de dados: **{origem}**")

if settings.use_sample:
    st.info(
        "Rodando com **dados de exemplo**. Para conectar suas planilhas, configure "
        "`config/sources.yaml` e as credenciais do Google, e defina `DATA_SOURCE=google` no `.env`.",
        icon="ℹ️",
    )

# ---------------------------------------------------------------------------
# Filtro de período
# ---------------------------------------------------------------------------
dmin, dmax = intervalo_datas(dados)
with st.sidebar:
    st.header("Filtros")
    periodo = st.date_input(
        "Período",
        value=(dmin.date(), dmax.date()),
        min_value=dmin.date(),
        max_value=dmax.date(),
    )
    st.divider()
    st.caption("CFO-Claude • consolidação de planilhas operacionais")

if isinstance(periodo, tuple) and len(periodo) == 2:
    inicio, fim = pd.Timestamp(periodo[0]), pd.Timestamp(periodo[1])
else:
    inicio, fim = dmin, dmax

dados = filtrar_periodo(dados, inicio, fim)
indicadores = kpis(dados)

# ---------------------------------------------------------------------------
# KPIs principais
# ---------------------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Receita (Vendas)", brl(indicadores.receita))
c2.metric("Custo de Produção", brl(indicadores.custo_producao))
c3.metric("Custo Logístico", brl(indicadores.custo_logistica))
c4.metric(
    "Resultado Operacional",
    brl(indicadores.resultado_operacional),
    delta=f"{indicadores.margem_pct:.1f}% de margem",
)

c5, c6, c7, c8 = st.columns(4)
c5.metric("Compras (Insumos)", brl(indicadores.compras))
c6.metric("Pedidos", f"{indicadores.pedidos:,}".replace(",", "."))
c7.metric("Ticket Médio", brl(indicadores.ticket_medio))
c8.metric("Qtd. Produzida", f"{indicadores.quantidade_produzida:,.0f}".replace(",", "."))

st.divider()

# ---------------------------------------------------------------------------
# Evolução mensal
# ---------------------------------------------------------------------------
st.subheader("Evolução mensal")
serie = monthly_series(dados)
if serie.empty:
    st.warning("Sem dados no período selecionado.")
else:
    fig = px.line(
        serie.reset_index().melt(id_vars="mes", var_name="Domínio", value_name="Valor (R$)"),
        x="mes",
        y="Valor (R$)",
        color="Domínio",
        markers=True,
    )
    fig.update_layout(xaxis_title="", legend_title="", height=380, margin=dict(t=20))
    st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------------------
# Rankings
# ---------------------------------------------------------------------------
col_a, col_b, col_c = st.columns(3)

with col_a:
    st.subheader("Top produtos (receita)")
    rk = top_n(dados, "vendas", "produto")
    if rk.empty:
        st.caption("Sem dados.")
    else:
        fig = px.bar(rk, x="valor_total", y="produto", orientation="h")
        fig.update_layout(yaxis=dict(autorange="reversed"), height=320, margin=dict(t=10))
        st.plotly_chart(fig, width="stretch")

with col_b:
    st.subheader("Top fornecedores (compras)")
    rk = top_n(dados, "compras", "fornecedor")
    if rk.empty:
        st.caption("Sem dados.")
    else:
        fig = px.bar(rk, x="valor_total", y="fornecedor", orientation="h")
        fig.update_layout(yaxis=dict(autorange="reversed"), height=320, margin=dict(t=10))
        st.plotly_chart(fig, width="stretch")

with col_c:
    st.subheader("Custo por destino (logística)")
    rk = top_n(dados, "logistica", "destino")
    if rk.empty:
        st.caption("Sem dados.")
    else:
        fig = px.bar(rk, x="custo_frete", y="destino", orientation="h")
        fig.update_layout(yaxis=dict(autorange="reversed"), height=320, margin=dict(t=10))
        st.plotly_chart(fig, width="stretch")

st.divider()

# ---------------------------------------------------------------------------
# Tabelas detalhadas
# ---------------------------------------------------------------------------
st.subheader("Dados detalhados")
abas = st.tabs(["Vendas", "Compras", "Produção", "Logística"])
for aba, nome in zip(abas, ["vendas", "compras", "producao", "logistica"]):
    with aba:
        df = dados.get(nome, pd.DataFrame())
        st.dataframe(df, width="stretch", height=320)
