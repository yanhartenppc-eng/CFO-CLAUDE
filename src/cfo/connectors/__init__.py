"""Conectores de leitura de dados brutos.

Um conector sabe entregar um DataFrame "cru" (colunas originais da planilha)
para um domínio. A normalização (renomear colunas, converter tipos) acontece
depois, na camada de ingestão.
"""

from __future__ import annotations

from typing import Protocol

import pandas as pd

from cfo.config import Settings


class Connector(Protocol):
    """Interface comum a todos os conectores."""

    def read_domain(self, name: str) -> pd.DataFrame:
        """Retorna os dados brutos do domínio, com as colunas originais."""
        ...


def get_connector(settings: Settings) -> Connector:
    """Seleciona o conector conforme a configuração."""
    if settings.use_sample:
        from cfo.connectors.sample import SampleConnector

        return SampleConnector()

    from cfo.connectors.google_sheets import GoogleSheetsConnector

    return GoogleSheetsConnector(settings)
