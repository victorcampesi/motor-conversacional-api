"""Testes automatizados para o motor conversacional e repositório SQL."""

from pathlib import Path

from app.database import init_db
from app.engine import MotorAtendimento
from app.repository import AtendimentoRepository


class FakeViaCepClient:
    """Dublê (stub) do ViaCepClient para testar offline sem depender da internet."""

    def consultar(self, cep: str) -> dict | None:
        if cep == "30130000":
            return {
                "cep": "30130-000",
                "logradouro": "Avenida Afonso Pena",
                "bairro": "Centro",
                "cidade": "Belo Horizonte",
                "uf": "MG",
            }
        return None


def _criar_motor(tmp_path: Path) -> tuple[MotorAtendimento, AtendimentoRepository]:
    db_path = tmp_path / "test_engine.db"
    init_db(db_path)
    repo = AtendimentoRepository(db_path)
    motor = MotorAtendimento(repo=repo, cep_client=FakeViaCepClient())
    return motor, repo


def test_fluxo_completo_consulta_cep(tmp_path: Path) -> None:
    motor, repo = _criar_motor(tmp_path)

    r1 = motor.processar_mensagem("31999990000", "Oi", nome="Ana")
    assert r1["estado_atual"] == "MENU"
    assert "Olá, Ana!" in r1["resposta"]

    r2 = motor.processar_mensagem("31999990000", "1")
    assert r2["estado_atual"] == "AGUARDANDO_CEP"

    r3 = motor.processar_mensagem("31999990000", "30130000")
    assert r3["estado_atual"] == "MENU"
    assert "Avenida Afonso Pena" in r3["resposta"]
    assert "Belo Horizonte/MG" in r3["resposta"]

    historico = repo.listar_historico_por_telefone("31999990000")
    assert len(historico) == 6  # 3 mensagens do usuário + 3 do bot


def test_cep_invalido_mantem_aguardando_cep(tmp_path: Path) -> None:
    motor, _ = _criar_motor(tmp_path)

    motor.processar_mensagem("31988887777", "Oi")
    motor.processar_mensagem("31988887777", "1")
    r_invalido = motor.processar_mensagem("31988887777", "123")

    assert r_invalido["estado_atual"] == "AGUARDANDO_CEP"
    assert "CEP inválido" in r_invalido["resposta"]


def test_saudacao_no_menu_nao_gera_erro(tmp_path: Path) -> None:
    motor, _ = _criar_motor(tmp_path)

    motor.processar_mensagem("31977776666", "Oi", nome="Carlos")
    r_oi = motor.processar_mensagem("31977776666", "oi")

    assert r_oi["estado_atual"] == "MENU"
    assert "Não entendi" not in r_oi["resposta"]
    assert "Olá, Carlos!" in r_oi["resposta"]


def test_transbordo_humano_e_metricas_sql(tmp_path: Path) -> None:
    motor, repo = _criar_motor(tmp_path)

    # Sessão 1: pede atendente humano
    motor.processar_mensagem("31911110001", "Oi")
    r_transbordo = motor.processar_mensagem("31911110001", "2")
    assert r_transbordo["estado_atual"] == "TRANSFERIDO_HUMANO"
    assert r_transbordo["ativa"] is False
    assert r_transbordo["transbordo_humano"] is True

    # Sessão 2: encerra pelo bot sem transbordo
    motor.processar_mensagem("31911110002", "Oi")
    r_encerra = motor.processar_mensagem("31911110002", "3")
    assert r_encerra["estado_atual"] == "ENCERRADO"
    assert r_encerra["ativa"] is False

    metricas = repo.obter_metricas()
    assert metricas["total_clientes"] == 2
    assert metricas["total_sessoes"] == 2
    assert metricas["sessoes_ativas"] == 0
    assert metricas["total_transbordos_humano"] == 1
    assert metricas["taxa_retencao_bot_percentual"] == 50.0
