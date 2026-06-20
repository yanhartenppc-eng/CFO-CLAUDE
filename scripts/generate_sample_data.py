"""Gera dados de exemplo (data/sample/*.csv) para rodar o sistema sem o Google.

Cenário fictício: uma empresa de café que vende, compra insumos, produz e
distribui. Os números são plausíveis e a geração é determinística (seed fixa),
então rodar de novo produz exatamente os mesmos arquivos.

Uso:
    python scripts/generate_sample_data.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "sample"

SEED = 42
PERIODO_INICIO = "2025-06-01"
PERIODO_FIM = "2026-06-15"

PRODUTOS = ["Café Torrado", "Café Moído", "Cápsula Espresso", "Café Gourmet", "Descafeinado"]
CLIENTES = ["Atacadão", "Mercado Central", "Padaria Real", "Rede Bom Preço", "Cafeteria Aroma"]
INSUMOS = ["Grãos Verdes", "Embalagem", "Filtro", "Etiqueta", "Cápsula Vazia"]
FORNECEDORES = ["Fazenda Sul", "EmbalaTudo", "PackPlus", "AgroGrãos", "Insumos MG"]
DESTINOS = ["Rio de Janeiro", "Belo Horizonte", "Curitiba", "Salvador", "Recife"]

# Preço médio por produto (R$/unidade) para gerar vendas coerentes.
PRECO_PRODUTO = {
    "Café Torrado": 28.0,
    "Café Moído": 32.0,
    "Cápsula Espresso": 45.0,
    "Café Gourmet": 58.0,
    "Descafeinado": 36.0,
}


def _datas(rng: np.random.Generator, n: int) -> pd.Series:
    dias = pd.date_range(PERIODO_INICIO, PERIODO_FIM, freq="D")
    escolhidas = rng.choice(len(dias), size=n)
    return pd.Series(dias[escolhidas]).dt.strftime("%Y-%m-%d")


def gerar_vendas(rng: np.random.Generator, n: int = 600) -> pd.DataFrame:
    produtos = rng.choice(PRODUTOS, size=n)
    quantidade = rng.integers(5, 200, size=n)
    # Variação de +-12% sobre o preço de tabela.
    precos = np.array([PRECO_PRODUTO[p] for p in produtos])
    fator = rng.normal(1.0, 0.12, size=n).clip(0.7, 1.4)
    valor_total = (quantidade * precos * fator).round(2)
    return pd.DataFrame(
        {
            "data": _datas(rng, n),
            "produto": produtos,
            "cliente": rng.choice(CLIENTES, size=n),
            "quantidade": quantidade,
            "valor_total": valor_total,
        }
    )


def gerar_compras(rng: np.random.Generator, n: int = 350) -> pd.DataFrame:
    quantidade = rng.integers(50, 500, size=n)
    custo_unit = rng.uniform(3.0, 22.0, size=n)
    return pd.DataFrame(
        {
            "data": _datas(rng, n),
            "insumo": rng.choice(INSUMOS, size=n),
            "fornecedor": rng.choice(FORNECEDORES, size=n),
            "quantidade": quantidade,
            "valor_total": (quantidade * custo_unit).round(2),
        }
    )


def gerar_producao(rng: np.random.Generator, n: int = 320) -> pd.DataFrame:
    quantidade = rng.integers(20, 400, size=n)
    custo_unit = rng.uniform(12.0, 30.0, size=n)
    return pd.DataFrame(
        {
            "data": _datas(rng, n),
            "produto": rng.choice(PRODUTOS, size=n),
            "quantidade": quantidade,
            "custo_total": (quantidade * custo_unit).round(2),
        }
    )


def gerar_logistica(rng: np.random.Generator, n: int = 280) -> pd.DataFrame:
    peso = rng.uniform(50, 1200, size=n).round(1)
    # Custo do frete cresce com o peso + componente fixo por rota.
    custo = (peso * rng.uniform(0.8, 1.6, size=n) + rng.uniform(80, 300, size=n)).round(2)
    return pd.DataFrame(
        {
            "data": _datas(rng, n),
            "origem": "Fábrica SP",
            "destino": rng.choice(DESTINOS, size=n),
            "peso_kg": peso,
            "custo_frete": custo,
        }
    )


def main() -> None:
    rng = np.random.default_rng(SEED)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    datasets = {
        "vendas": gerar_vendas(rng),
        "compras": gerar_compras(rng),
        "producao": gerar_producao(rng),
        "logistica": gerar_logistica(rng),
    }

    for nome, df in datasets.items():
        destino = OUT_DIR / f"{nome}.csv"
        df.sort_values("data").to_csv(destino, index=False)
        print(f"  {nome:10s} -> {destino.relative_to(ROOT)}  ({len(df)} linhas)")

    print("\nDados de exemplo gerados com sucesso.")


if __name__ == "__main__":
    main()
