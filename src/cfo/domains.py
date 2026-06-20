"""Definição dos domínios e do schema canônico de cada planilha.

Um "domínio" é uma área operacional (vendas, compras, produção, logística).
Cada domínio declara as colunas que o sistema espera depois da normalização,
o tipo de cada uma, qual coluna representa a data e qual representa o valor
monetário principal (usado nos indicadores).

Adicionar um novo domínio = adicionar uma entrada em DOMAINS aqui e a fonte
correspondente em config/sources.yaml.
"""

from __future__ import annotations

from dataclasses import dataclass, field


# Tipos suportados na normalização. Mantidos como strings simples para o
# schema ficar legível e fácil de estender.
DATE = "date"
TEXT = "text"
NUMBER = "number"


@dataclass(frozen=True)
class Domain:
    """Contrato de dados de uma área operacional."""

    name: str
    # Coluna interna -> tipo esperado.
    fields: dict[str, str]
    # Coluna de data usada para agregações temporais.
    date_field: str
    # Coluna monetária principal (receita ou custo) usada nos indicadores.
    value_field: str
    # Rótulo amigável para exibição.
    label: str = ""
    # Indica se o valor é receita (True) ou custo (False) na ótica do caixa.
    is_revenue: bool = False

    def required_columns(self) -> list[str]:
        return list(self.fields.keys())


DOMAINS: dict[str, Domain] = {
    "vendas": Domain(
        name="vendas",
        label="Vendas",
        is_revenue=True,
        fields={
            "data": DATE,
            "produto": TEXT,
            "cliente": TEXT,
            "quantidade": NUMBER,
            "valor_total": NUMBER,
        },
        date_field="data",
        value_field="valor_total",
    ),
    "compras": Domain(
        name="compras",
        label="Compras",
        is_revenue=False,
        fields={
            "data": DATE,
            "insumo": TEXT,
            "fornecedor": TEXT,
            "quantidade": NUMBER,
            "valor_total": NUMBER,
        },
        date_field="data",
        value_field="valor_total",
    ),
    "producao": Domain(
        name="producao",
        label="Produção",
        is_revenue=False,
        fields={
            "data": DATE,
            "produto": TEXT,
            "quantidade": NUMBER,
            "custo_total": NUMBER,
        },
        date_field="data",
        value_field="custo_total",
    ),
    "logistica": Domain(
        name="logistica",
        label="Logística",
        is_revenue=False,
        fields={
            "data": DATE,
            "origem": TEXT,
            "destino": TEXT,
            "peso_kg": NUMBER,
            "custo_frete": NUMBER,
        },
        date_field="data",
        value_field="custo_frete",
    ),
}


def get_domain(name: str) -> Domain:
    try:
        return DOMAINS[name]
    except KeyError as exc:
        disponiveis = ", ".join(DOMAINS)
        raise KeyError(
            f"Domínio '{name}' não existe. Domínios disponíveis: {disponiveis}."
        ) from exc
