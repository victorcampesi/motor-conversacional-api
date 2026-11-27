"""Cliente de integração com APIs REST externas (ViaCEP)."""

import httpx


class ViaCepClient:
    """Consulta endereços a partir de um CEP usando a API pública do ViaCEP."""

    BASE_URL = "https://viacep.com.br/ws"

    def __init__(self, timeout: float = 5.0) -> None:
        self._timeout = timeout

    def consultar(self, cep: str) -> dict | None:
        """Retorna os dados do endereço para um CEP de 8 dígitos ou None se inválido/indisponível."""
        cep_limpo = "".join(char for char in cep if char.isdigit())
        if len(cep_limpo) != 8:
            return None

        url = f"{self.BASE_URL}/{cep_limpo}/json/"
        try:
            response = httpx.get(url, timeout=self._timeout)
            response.raise_for_status()
            dados = response.json()
        except httpx.HTTPError:
            return None

        if dados.get("erro"):
            return None

        return {
            "cep": dados.get("cep", cep_limpo),
            "logradouro": dados.get("logradouro", ""),
            "bairro": dados.get("bairro", ""),
            "cidade": dados.get("localidade", ""),
            "uf": dados.get("uf", ""),
        }
