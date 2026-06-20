"""Carregamento de configuração: variáveis de ambiente e fontes (sources.yaml).

Decide automaticamente entre ler do Google Sheets ou usar os dados de exemplo:
- DATA_SOURCE=google  -> usa o conector do Google Sheets
- DATA_SOURCE=sample  -> usa os CSVs em data/sample/
- vazio/ausente       -> "google" se houver credenciais, senão "sample"
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml
from dotenv import load_dotenv

# Raiz do projeto (três níveis acima deste arquivo: src/cfo/config.py).
ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class SourceConfig:
    """Configuração de uma fonte (planilha) de um domínio."""

    spreadsheet_id: str
    worksheet: str
    # Mapa coluna_da_planilha -> coluna_interna (opcional).
    columns: dict[str, str]


@dataclass(frozen=True)
class Settings:
    data_source: str  # "google" | "sample"
    credentials_file: Path
    sources_config: Path
    sources: dict[str, SourceConfig]

    @property
    def use_sample(self) -> bool:
        return self.data_source == "sample"


def _resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def _load_sources(path: Path) -> dict[str, SourceConfig]:
    """Lê o sources.yaml. Ausência do arquivo não é erro (modo sample)."""
    if not path.exists():
        return {}

    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    domains = raw.get("domains", {})

    sources: dict[str, SourceConfig] = {}
    for name, cfg in domains.items():
        # Inverte o mapa do YAML (interno: planilha) para (planilha: interno),
        # que é a direção usada na renomeação durante a ingestão.
        col_map = {v: k for k, v in (cfg.get("columns") or {}).items()}
        sources[name] = SourceConfig(
            spreadsheet_id=str(cfg.get("spreadsheet_id", "")).strip(),
            worksheet=str(cfg.get("worksheet", "")).strip(),
            columns=col_map,
        )
    return sources


def load_settings() -> Settings:
    credentials_file = _resolve_path(
        os.getenv("GOOGLE_CREDENTIALS_FILE", "service_account.json")
    )
    sources_config = _resolve_path(os.getenv("SOURCES_CONFIG", "config/sources.yaml"))

    # Decide a fonte de dados.
    data_source = (os.getenv("DATA_SOURCE") or "").strip().lower()
    if data_source not in {"google", "sample"}:
        data_source = "google" if credentials_file.exists() else "sample"

    return Settings(
        data_source=data_source,
        credentials_file=credentials_file,
        sources_config=sources_config,
        sources=_load_sources(sources_config),
    )
