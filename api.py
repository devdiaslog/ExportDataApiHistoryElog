import requests
from datetime import date
from config import URL_DATA


def fetch_data(
    token: str,
    start_date: date,
    end_date: date,
    divisao: str | None = None,
) -> list[dict]:
    """
    Busca os dados do relatório na API.

    Parâmetros:
        token     - Token de autenticação (obrigatório)
        start_date - Data de início da consulta
        end_date   - Data de fim da consulta
        divisao    - Divisão: "Poli Macaé", "TT Rio", "TT Macaé" ou None (Todos)

    Retorna lista de registros (list[dict]).
    """
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }

    params: dict = {
        "start_date": start_date.strftime("%Y-%m-%d"),
        "end_date": end_date.strftime("%Y-%m-%d"),
    }

    if divisao and divisao.lower() != "todos":
        params["divisao"] = divisao

    response = requests.get(URL_DATA, headers=headers, params=params, timeout=60)

    if response.status_code == 401:
        raise PermissionError("Token inválido ou expirado. Faça login novamente.")

    if response.status_code != 200:
        raise ConnectionError(
            f"Erro ao buscar dados. Status {response.status_code}: {response.text}"
        )

    body = response.json()

    # Suporte a diferentes formatos de resposta da API
    if isinstance(body, list):
        return body
    if isinstance(body, dict):
        for key in ("data", "records", "results", "items", "list"):
            if key in body and isinstance(body[key], list):
                return body[key]
        # Retorna dicionário encapsulado numa lista se não encontrar lista
        return [body]

    return []
