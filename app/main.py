"""Ponto de entrada da API REST com FastAPI."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.database import init_db
from app.engine import MotorAtendimento
from app.repository import AtendimentoRepository
from app.schemas import MensagemEntrada, MensagemSaida


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Inicializa o banco de dados SQLite ao subir a aplicação."""
    init_db()
    yield


app = FastAPI(
    title="Motor Conversacional API",
    description="API REST para orquestração de fluxos conversacionais, histórico SQL e métricas.",
    version="1.0.0",
    lifespan=lifespan,
)

repo = AtendimentoRepository()
motor = MotorAtendimento(repo=repo)


@app.get("/health", tags=["Sistema"])
def health_check() -> dict:
    """Verifica se a API está online."""
    return {"status": "ok", "servico": "Motor Conversacional API"}


@app.post("/mensagem", response_model=MensagemSaida, tags=["Conversa"])
def enviar_mensagem(payload: MensagemEntrada) -> dict:
    """Recebe uma mensagem do usuário e retorna a resposta do chatbot."""
    return motor.processar_mensagem(
        telefone=payload.telefone,
        texto=payload.texto,
        nome=payload.nome,
    )


@app.get("/sessoes/{telefone}", tags=["Conversa"])
def consultar_historico(telefone: str) -> dict:
    """Retorna o histórico completo de mensagens de um telefone."""
    historico = repo.listar_historico_por_telefone(telefone)
    if not historico:
        raise HTTPException(status_code=404, detail="Nenhuma conversa encontrada para este telefone.")
    return {"telefone": telefone, "total_mensagens": len(historico), "mensagens": historico}


@app.get("/metricas", tags=["Analytics"])
def consultar_metricas() -> dict:
    """Retorna métricas consolidadas de atendimento calculadas via SQL."""
    return repo.obter_metricas()
