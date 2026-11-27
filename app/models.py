"""Modelos de domínio do motor conversacional usando Programação Orientada a Objetos."""

from dataclasses import dataclass


@dataclass
class Cliente:
    """Representa um usuário que interage com o chatbot."""

    id: int
    telefone: str
    nome: str | None = None


@dataclass
class Sessao:
    """Representa uma sessão de atendimento e seu estado atual na máquina de estados."""

    id: int
    cliente_id: int
    estado_atual: str = "INICIO"
    ativa: bool = True
    transbordo_humano: bool = False


@dataclass
class Mensagem:
    """Representa uma mensagem trocada entre usuário e bot em uma sessão."""

    id: int
    sessao_id: int
    remetente: str
    conteudo: str
    criado_em: str | None = None
