"""Testes da normalização e parsing de dados."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from cfo.domains import get_domain
from cfo.ingestion import _to_date, _to_number, normalize


def test_to_date_iso_nao_inverte_dia_e_mes():
    # Formato ISO: 2025-06-01 deve virar 1º de junho, não 6 de janeiro.
    resultado = _to_date(pd.Series(["2025-06-01", "2026-06-15"]))
    assert resultado[0] == pd.Timestamp("2025-06-01")
    assert resultado[1] == pd.Timestamp("2026-06-15")


def test_to_date_formato_brasileiro():
    # Formato BR dd/mm/aaaa: 01/06/2025 deve virar 1º de junho.
    resultado = _to_date(pd.Series(["01/06/2025", "15/12/2025"]))
    assert resultado[0] == pd.Timestamp("2025-06-01")
    assert resultado[1] == pd.Timestamp("2025-12-15")


def test_to_number_formato_brasileiro():
    entrada = pd.Series(["R$ 1.234,56", "2.000,00", "R$ 50", "abc", ""])
    resultado = _to_number(entrada)
    assert resultado[0] == pytest.approx(1234.56)
    assert resultado[1] == pytest.approx(2000.00)
    assert resultado[2] == pytest.approx(50.0)
    assert np.isnan(resultado[3])
    assert np.isnan(resultado[4])


def test_to_number_formato_americano():
    entrada = pd.Series(["1,234.56", "1000.5"])
    resultado = _to_number(entrada)
    assert resultado[0] == pytest.approx(1234.56)
    assert resultado[1] == pytest.approx(1000.5)


def test_normalize_renomeia_e_valida():
    bruto = pd.DataFrame(
        {
            "Data": ["2025-01-10", "2025-02-15"],
            "Produto": ["Café", "Chá"],
            "Cliente": ["A", "B"],
            "Quantidade": ["10", "20"],
            "Valor Total": ["R$ 100,00", "R$ 250,50"],
        }
    )
    rename = {
        "Data": "data",
        "Produto": "produto",
        "Cliente": "cliente",
        "Quantidade": "quantidade",
        "Valor Total": "valor_total",
    }
    out = normalize(bruto, get_domain("vendas"), rename)

    assert list(out.columns) == ["data", "produto", "cliente", "quantidade", "valor_total"]
    assert pd.api.types.is_datetime64_any_dtype(out["data"])
    assert out["valor_total"].sum() == pytest.approx(350.50)


def test_normalize_erro_coluna_faltando():
    bruto = pd.DataFrame({"data": ["2025-01-01"], "produto": ["X"]})
    with pytest.raises(ValueError, match="colunas obrigatórias ausentes"):
        normalize(bruto, get_domain("vendas"), {})
