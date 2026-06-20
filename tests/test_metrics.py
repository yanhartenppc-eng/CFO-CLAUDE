"""Testes do cálculo de indicadores."""

from __future__ import annotations

import pandas as pd
import pytest

from cfo.metrics import kpis, monthly_series, top_n


@pytest.fixture
def dados():
    return {
        "vendas": pd.DataFrame(
            {
                "data": pd.to_datetime(["2025-01-05", "2025-01-20", "2025-02-10"]),
                "produto": ["Café", "Chá", "Café"],
                "cliente": ["A", "B", "A"],
                "quantidade": [10.0, 5.0, 8.0],
                "valor_total": [1000.0, 500.0, 800.0],
            }
        ),
        "compras": pd.DataFrame(
            {
                "data": pd.to_datetime(["2025-01-08"]),
                "insumo": ["Grãos"],
                "fornecedor": ["Fazenda"],
                "quantidade": [100.0],
                "valor_total": [600.0],
            }
        ),
        "producao": pd.DataFrame(
            {
                "data": pd.to_datetime(["2025-01-15"]),
                "produto": ["Café"],
                "quantidade": [50.0],
                "custo_total": [900.0],
            }
        ),
        "logistica": pd.DataFrame(
            {
                "data": pd.to_datetime(["2025-02-01"]),
                "origem": ["SP"],
                "destino": ["RJ"],
                "peso_kg": [200.0],
                "custo_frete": [300.0],
            }
        ),
    }


def test_kpis(dados):
    k = kpis(dados)
    assert k.receita == pytest.approx(2300.0)
    assert k.compras == pytest.approx(600.0)
    assert k.custo_producao == pytest.approx(900.0)
    assert k.custo_logistica == pytest.approx(300.0)
    assert k.pedidos == 3
    assert k.ticket_medio == pytest.approx(2300.0 / 3)
    # Resultado = receita - produção - logística (modelo simplificado).
    assert k.resultado_operacional == pytest.approx(2300.0 - 900.0 - 300.0)
    assert k.margem_pct == pytest.approx((1100.0 / 2300.0) * 100)


def test_kpis_dados_vazios():
    k = kpis({})
    assert k.receita == 0.0
    assert k.ticket_medio == 0.0
    assert k.margem_pct == 0.0


def test_monthly_series(dados):
    serie = monthly_series(dados)
    assert "Vendas" in serie.columns
    # Janeiro: 1000 + 500 = 1500 de vendas.
    jan = pd.Timestamp("2025-01-01")
    assert serie.loc[jan, "Vendas"] == pytest.approx(1500.0)


def test_top_n(dados):
    rk = top_n(dados, "vendas", "produto")
    assert rk.iloc[0]["produto"] == "Café"
    assert rk.iloc[0]["valor_total"] == pytest.approx(1800.0)
