import requests
from config import URL_LOGIN


def login(email: str, password: str) -> str:
    """
    Autentica na API e retorna o token de acesso.
    Lança exceção em caso de falha.
    """
    payload = {"email": email, "password": password}

    response = requests.post(URL_LOGIN, json=payload, timeout=30)

    if response.status_code == 200:
        data = response.json()
        token = data.get("token") or data.get("access_token") or data.get("data", {}).get("token")
        if not token:
            raise ValueError(f"Token não encontrado na resposta: {data}")
        return token

    if response.status_code == 401:
        raise PermissionError("Email ou senha inválidos.")

    raise ConnectionError(
        f"Falha no login. Status {response.status_code}: {response.text}"
    )
