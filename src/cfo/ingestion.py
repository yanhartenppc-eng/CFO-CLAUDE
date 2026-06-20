"""Ingestão: lê os dados brutos via conector e normaliza para o schema canônico.

Etapas por domínio:
  1. Lê o DataFrame bruto (conector).
  2. Renomeia colunas conforme o mapa de config/sources.yaml.
  3. Converte tipos (datas, números no padrão BR, textos).
  4. Valida a presença das colunas obrigatórias.
  5. Remove linhas totalmente vazias.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from cfo.config import Settings, load_settings
from cfo.connectors import Connector, get_connector
from cfo.domains import DATE, DOMAINS, NUMBER, TEXT, Domain, get_domain

# Caracteres ignorados ao interpretar números (moeda, espaços, etc.).
_CURRENCY_NOISE = re.compile(r"[^\d,.\-]")


def _to_date(series: pd.Series) -> pd.Series:
    """Converte para data lidando com ISO (2025-06-01) e BR (01/06/2025).

    O 'dayfirst' do pandas é aplicado à série inteira, e ativá-lo corrompe datas
    ISO (interpreta YYYY-MM-DD como YYYY-DD-MM). Por isso detectamos o formato:
    se a maioria dos valores for ISO, parseia sem dayfirst; caso contrário,
    assume o padrão brasileiro dia/mês/ano.
    """
    if pd.api.types.is_datetime64_any_dtype(series):
        return series

    texto = series.astype("string").str.strip()
    nao_nulos = texto.notna() & (texto != "")
    eh_iso = texto.str.match(r"^\d{4}-\d{1,2}-\d{1,2}")
    if nao_nulos.any() and eh_iso[nao_nulos].mean() >= 0.5:
        return pd.to_datetime(texto, errors="coerce")
    return pd.to_datetime(texto, errors="coerce", dayfirst=True)


def _to_number(series: pd.Series) -> pd.Series:
    """Converte para float aceitando formatos como 'R$ 1.234,56' e '1,234.56'."""
    if pd.api.types.is_numeric_dtype(series):
        return series.astype(float)

    def parse(value: object) -> float:
        if value is None or (isinstance(value, float) and np.isnan(value)):
            return np.nan
        text = _CURRENCY_NOISE.sub("", str(value)).strip()
        if not text:
            return np.nan
        # Heurística BR: se houver "," e ela vier depois do último ".",
        # então "," é decimal e "." é separador de milhar.
        if "," in text and text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
        try:
            return float(text)
        except ValueError:
            return np.nan

    return series.map(parse).astype(float)


def _coerce(df: pd.DataFrame, domain: Domain) -> pd.DataFrame:
    """Aplica os tipos declarados no schema do domínio."""
    out = df.copy()
    for column, dtype in domain.fields.items():
        if dtype == DATE:
            out[column] = _to_date(out[column])
        elif dtype == NUMBER:
            out[column] = _to_number(out[column])
        elif dtype == TEXT:
            out[column] = out[column].astype("string").str.strip()
    return out


def normalize(df: pd.DataFrame, domain: Domain, rename_map: dict[str, str]) -> pd.DataFrame:
    """Renomeia, valida e tipa um DataFrame bruto de acordo com o domínio."""
    out = df.rename(columns=rename_map) if rename_map else df.copy()

    missing = [c for c in domain.required_columns() if c not in out.columns]
    if missing:
        raise ValueError(
            f"Domínio '{domain.name}': colunas obrigatórias ausentes {missing}. "
            f"Colunas recebidas: {list(out.columns)}. "
            "Ajuste o mapeamento 'columns' em config/sources.yaml."
        )

    # Mantém apenas as colunas do schema, na ordem declarada.
    out = out[domain.required_columns()]
    out = _coerce(out, domain)

    # Descarta linhas sem nenhum dado útil.
    out = out.dropna(how="all").reset_index(drop=True)
    return out


def load_domain(
    name: str, settings: Settings | None = None, connector: Connector | None = None
) -> pd.DataFrame:
    settings = settings or load_settings()
    connector = connector or get_connector(settings)
    domain = get_domain(name)

    raw = connector.read_domain(name)
    rename_map = settings.sources.get(name).columns if name in settings.sources else {}
    return normalize(raw, domain, rename_map)


def load_all(settings: Settings | None = None) -> dict[str, pd.DataFrame]:
    """Carrega e normaliza todos os domínios. Retorna {nome: DataFrame}."""
    settings = settings or load_settings()
    connector = get_connector(settings)
    return {
        name: load_domain(name, settings=settings, connector=connector)
        for name in DOMAINS
    }
