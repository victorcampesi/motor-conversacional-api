"""Testes de integração para os endpoints REST do FastAPI."""

from pathlib import Path

from fastapi.testclient import TestClient

import app.main as main_module
from app.database import init_db
from app.engine import MotorAtendimento
from app.repository import AtendimentoRepository


def _criar_client_isolado(tmp_path: Path) -> TestClient:
    db_path = tmp_path / "test_api.db"
    init_db(db_path)
    repo = AtendimentoRepository(db_path)
    main_module.repo = repo
    main_module.motor = MotorAtendimento(repo=repo)
    return TestClient(main_module.app)


def test_health_check(tmp_path: Path) -> None:
    client = _criar_client_isolado(tmp_path)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_fluxo_mensagem_historico_e_metricas(tmp_path: Path) -> None:
    client = _criar_client_isolado(tmp_path)

    resp_msg = client.post(
        "/mensagem",
        json={"telefone": "31999991111", "texto": "Oi", "nome": "Maria"},
    )
    assert resp_msg.status_code == 200
    dados_msg = resp_msg.json()
    assert dados_msg["estado_atual"] == "MENU"
    assert "Olá, Maria!" in dados_msg["resposta"]

    resp_hist = client.get("/sessoes/31999991111")
    assert resp_hist.status_code == 200
    assert resp_hist.json()["total_mensagens"] == 2

    resp_met = client.get("/metricas")
    assert resp_met.status_code == 200
    assert resp_met.json()["total_sessoes"] == 1


def test_historico_telefone_inexistente_retorna_404(tmp_path: Path) -> None:
    client = _criar_client_isolado(tmp_path)
    response = client.get("/sessoes/00000000000")

    assert response.status_code == 404
