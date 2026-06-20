"""Cálculo de indicadores a partir dos dados normalizados.

Trabalha sobre o dicionário {dominio: DataFrame} produzido pela ingestão e
entrega os números consumidos pelo dashboard: KPIs do topo, séries mensais e
rankings (top produtos, fornecedores, rotas).

Observação sobre o resultado operacional: este é um modelo SIMPLIFICADO.
Considera-se que o custo de produção já incorpora os insumos comprados, então
o resultado é Receita - Custo de Produção - Custo Logístico. As compras são
exibidas como indicador de volume de aquisição, não somadas de novo ao custo,
para evitar dupla contagem. Ajuste conforme o seu modelo contábil.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from cfo.domains import DOMAINS, get_domain


@dataclass(frozen=True)
class KPIs:
    receita: float
    compras: float
    custo_producao: float
    custo_logistica: float
    quantidade_vendida: float
    quantidade_produzida: float
    pedidos: int
    ticket_medio: float
    resultado_operacional: float
    margem_pct: float


def _sum(df: pd.DataFrame, column: str) -> float:
    if df.empty or column not in df.columns:
        return 0.0
    return float(df[column].sum())


def kpis(data: dict[str, pd.DataFrame]) -> KPIs:
    vendas = data.get("vendas", pd.DataFrame())
    compras = data.get("compras", pd.DataFrame())
    producao = data.get("producao", pd.DataFrame())
    logistica = data.get("logistica", pd.DataFrame())

    receita = _sum(vendas, "valor_total")
    compras_total = _sum(compras, "valor_total")
    custo_producao = _sum(producao, "custo_total")
    custo_logistica = _sum(logistica, "custo_frete")

    qtd_vendida = _sum(vendas, "quantidade")
    qtd_produzida = _sum(producao, "quantidade")
    pedidos = 0 if vendas.empty else len(vendas)
    ticket_medio = receita / pedidos if pedidos else 0.0

    resultado = receita - custo_producao - custo_logistica
    margem_pct = (resultado / receita * 100) if receita else 0.0

    return KPIs(
        receita=receita,
        compras=compras_total,
        custo_producao=custo_producao,
        custo_logistica=custo_logistica,
        quantidade_vendida=qtd_vendida,
        quantidade_produzida=qtd_produzida,
        pedidos=pedidos,
        ticket_medio=ticket_medio,
        resultado_operacional=resultado,
        margem_pct=margem_pct,
    )


def monthly_series(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Soma o valor principal de cada domínio por mês.

    Retorna um DataFrame com índice 'mes' e uma coluna por domínio.
    """
    series: dict[str, pd.Series] = {}
    for name, df in data.items():
        domain = get_domain(name)
        if df.empty or domain.date_field not in df or domain.value_field not in df:
            continue
        valido = df.dropna(subset=[domain.date_field])
        if valido.empty:
            continue
        mes = valido[domain.date_field].dt.to_period("M").dt.to_timestamp()
        series[domain.label] = valido.groupby(mes)[domain.value_field].sum()

    if not series:
        return pd.DataFrame()

    resultado = pd.DataFrame(series).fillna(0.0).sort_index()
    resultado.index.name = "mes"
    return resultado


def top_n(
    data: dict[str, pd.DataFrame],
    domain_name: str,
    group_column: str,
    n: int = 10,
) -> pd.DataFrame:
    """Ranking dos maiores por valor principal do domínio (ex.: top produtos)."""
    domain = get_domain(domain_name)
    df = data.get(domain_name, pd.DataFrame())
    if df.empty or group_column not in df.columns:
        return pd.DataFrame(columns=[group_column, domain.value_field])

    ranking = (
        df.groupby(group_column)[domain.value_field]
        .sum()
        .sort_values(ascending=False)
        .head(n)
        .reset_index()
    )
    return ranking


def available_domains(data: dict[str, pd.DataFrame]) -> list[str]:
    """Domínios que vieram com dados (para o dashboard não quebrar se faltar um)."""
    return [name for name in DOMAINS if not data.get(name, pd.DataFrame()).empty]
