"""Schemas Pydantic (DTOs) para validação de entrada e saída da API REST."""

from pydantic import BaseModel, Field


class MensagemEntrada(BaseModel):
    """Payload esperado no endpoint POST /mensagem."""

    telefone: str = Field(..., min_length=8, examples=["31999990000"])
    texto: str = Field(..., min_length=1, examples=["Oi"])
    nome: str | None = Field(default=None, examples=["Maria"])


class MensagemSaida(BaseModel):
    """Resposta estruturada retornada pelo motor conversacional."""

    sessao_id: int
    estado_atual: str
    ativa: bool
    transbordo_humano: bool
    resposta: str
