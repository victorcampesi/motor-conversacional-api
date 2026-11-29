"""Motor conversacional (máquina de estados) em Programação Orientada a Objetos."""

from app.integrations import ViaCepClient
from app.models import Sessao
from app.repository import AtendimentoRepository


class MotorAtendimento:
    """Orquestra o fluxo da conversa, persiste histórico e integra serviços externos."""

    MENU_PRINCIPAL = (
        "Como posso ajudar hoje?\n"
        "1 - Consultar endereço e prazo por CEP\n"
        "2 - Falar com atendente humano\n"
        "3 - Encerrar atendimento"
    )

    def __init__(
        self,
        repo: AtendimentoRepository,
        cep_client: ViaCepClient | None = None,
    ) -> None:
        self._repo = repo
        self._cep_client = cep_client or ViaCepClient()

    def processar_mensagem(
        self,
        telefone: str,
        texto: str,
        nome: str | None = None,
    ) -> dict:
        """Processa uma mensagem recebida, atualiza a sessão e retorna a resposta do bot."""
        cliente = self._repo.obter_ou_criar_cliente(telefone=telefone, nome=nome)
        sessao = self._repo.obter_ou_criar_sessao_ativa(cliente_id=cliente.id)

        texto_limpo = texto.strip()
        self._repo.registrar_mensagem(sessao.id, "USUARIO", texto_limpo)

        resposta, novo_estado, ativa, transbordo = self._decidir_proximo_passo(
            sessao=sessao,
            texto=texto_limpo,
            nome=cliente.nome,
        )

        self._repo.atualizar_sessao(
            sessao_id=sessao.id,
            estado_atual=novo_estado,
            ativa=ativa,
            transbordo_humano=transbordo,
        )
        self._repo.registrar_mensagem(sessao.id, "BOT", resposta)

        return {
            "sessao_id": sessao.id,
            "estado_atual": novo_estado,
            "ativa": ativa,
            "transbordo_humano": transbordo,
            "resposta": resposta,
        }

    def _decidir_proximo_passo(
        self,
        sessao: Sessao,
        texto: str,
        nome: str | None,
    ) -> tuple[str, str, bool, bool]:
        """Máquina de estados: retorna (resposta, novo_estado, ativa, transbordo_humano)."""
        comando = texto.lower()

        if sessao.estado_atual == "INICIO":
            saudacao = f"Olá, {nome}!" if nome else "Olá!"
            return f"{saudacao} {self.MENU_PRINCIPAL}", "MENU", True, False

        if sessao.estado_atual == "MENU":
            if comando in {"oi", "olá", "ola", "menu", "bom dia", "boa tarde", "boa noite"}:
                saudacao = f"Olá, {nome}!" if nome else "Olá!"
                return f"{saudacao} {self.MENU_PRINCIPAL}", "MENU", True, False

            if comando in {"1", "cep"} or "cep" in comando:
                return (
                    "Por favor, digite o CEP com 8 números (ex: 30130000):",
                    "AGUARDANDO_CEP",
                    True,
                    False,
                )

            if comando in {"2", "humano", "atendente"} or "humano" in comando:
                return (
                    "Entendido! Estou transferindo seu atendimento para um especialista humano.",
                    "TRANSFERIDO_HUMANO",
                    False,
                    True,
                )

            if comando in {"3", "sair", "encerrar"}:
                return (
                    "Atendimento encerrado. Se precisar novamente, é só enviar uma mensagem!",
                    "ENCERRADO",
                    False,
                    False,
                )

            return (
                f"Não entendi sua opção.\n{self.MENU_PRINCIPAL}",
                "MENU",
                True,
                False,
            )

        if sessao.estado_atual == "AGUARDANDO_CEP":
            if comando in {"voltar", "menu"}:
                return self.MENU_PRINCIPAL, "MENU", True, False

            digitos = "".join(char for char in texto if char.isdigit())
            if len(digitos) != 8:
                return (
                    "CEP inválido. Digite 8 números (ex: 30130000) ou 'menu' para voltar:",
                    "AGUARDANDO_CEP",
                    True,
                    False,
                )

            endereco = self._cep_client.consultar(digitos)
            if not endereco:
                return (
                    "Não encontrei esse CEP (ou o serviço está instável). "
                    "Tente outro CEP ou digite 'menu' para voltar:",
                    "AGUARDANDO_CEP",
                    True,
                    False,
                )

            logradouro = endereco["logradouro"] or "Logradouro não informado"
            bairro = endereco["bairro"] or "Bairro não informado"
            resposta = (
                f"Endereço encontrado ({endereco['cep']}):\n"
                f"{logradouro}, {bairro} - {endereco['cidade']}/{endereco['uf']}.\n"
                "Prazo estimado de entrega: 3 a 5 dias úteis.\n\n"
                f"Deseja mais alguma coisa?\n{self.MENU_PRINCIPAL}"
            )
            return resposta, "MENU", True, False

        return self.MENU_PRINCIPAL, "MENU", True, False


if __name__ == "__main__":
    from app.database import init_db

    init_db()
    motor = MotorAtendimento(repo=AtendimentoRepository())
    print("=== Simulador do Motor Conversacional (digite 'q' para sair) ===")
    telefone_teste = input("Telefone (Enter para 31999990000): ").strip() or "31999990000"
    nome_teste = input("Seu nome (opcional, Enter para pular): ").strip() or None
    while True:
        entrada = input("\nVocê: ")
        if entrada.strip().lower() == "q":
            break
        resultado = motor.processar_mensagem(
            telefone=telefone_teste,
            texto=entrada,
            nome=nome_teste,
        )
        print(f"Bot [{resultado['estado_atual']}]:\n{resultado['resposta']}")
        if not resultado["ativa"]:
            print("\n=== Sessão finalizada. ===")
            break
