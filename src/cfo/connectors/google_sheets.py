"""Conector do Google Sheets via gspread + conta de serviço.

Pré-requisitos:
  1. Criar um projeto no Google Cloud e habilitar a "Google Sheets API".
  2. Criar uma Service Account e baixar o JSON de credenciais.
  3. Compartilhar cada planilha com o e-mail da Service Account (acesso leitor).
  4. Apontar GOOGLE_CREDENTIALS_FILE no .env para esse JSON.
"""

from __future__ import annotations

from functools import cached_property

import pandas as pd

from cfo.config import Settings

# Escopo somente-leitura: o sistema apenas lê as planilhas, nunca escreve.
SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]


class GoogleSheetsConnector:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @cached_property
    def _client(self):
        # Import tardio: só exige as libs do Google quando realmente usadas.
        import gspread
        from google.oauth2.service_account import Credentials

        if not self.settings.credentials_file.exists():
            raise FileNotFoundError(
                "Credenciais do Google não encontradas em "
                f"{self.settings.credentials_file}. Configure GOOGLE_CREDENTIALS_FILE "
                "no .env ou use DATA_SOURCE=sample."
            )

        creds = Credentials.from_service_account_file(
            str(self.settings.credentials_file), scopes=SCOPES
        )
        return gspread.authorize(creds)

    def read_domain(self, name: str) -> pd.DataFrame:
        source = self.settings.sources.get(name)
        if source is None or not source.spreadsheet_id:
            raise KeyError(
                f"Domínio '{name}' não está configurado em "
                f"{self.settings.sources_config}. Adicione spreadsheet_id e worksheet."
            )

        spreadsheet = self._client.open_by_key(source.spreadsheet_id)
        worksheet = (
            spreadsheet.worksheet(source.worksheet)
            if source.worksheet
            else spreadsheet.sheet1
        )

        # get_all_records usa a primeira linha como cabeçalho.
        records = worksheet.get_all_records()
        return pd.DataFrame(records)
