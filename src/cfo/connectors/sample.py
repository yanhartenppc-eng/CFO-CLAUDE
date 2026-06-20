"""Conector de dados de exemplo (CSVs locais em data/sample/).

Permite rodar todo o sistema sem credenciais do Google, útil para
desenvolvimento, testes e demonstração do dashboard.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from cfo.config import ROOT

SAMPLE_DIR = ROOT / "data" / "sample"


class SampleConnector:
    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = base_dir or SAMPLE_DIR

    def read_domain(self, name: str) -> pd.DataFrame:
        path = self.base_dir / f"{name}.csv"
        if not path.exists():
            raise FileNotFoundError(
                f"Arquivo de exemplo não encontrado: {path}. "
                "Rode 'python scripts/generate_sample_data.py' para gerá-lo."
            )
        return pd.read_csv(path)
