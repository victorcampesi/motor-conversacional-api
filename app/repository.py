"""Camada de acesso a dados (Repository) com consultas SQL puras no SQLite."""

from pathlib import Path

from app.database import DB_PATH, get_connection
from app.models import Cliente, Sessao


class AtendimentoRepository:
    """Encapsula operações SQL para clientes, sessões e mensagens."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path

    def obter_ou_criar_cliente(self, telefone: str, nome: str | None = None) -> Cliente:
        """Busca um cliente pelo telefone ou cria um novo registro se não existir."""
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT id, telefone, nome FROM clientes WHERE telefone = ?",
                (telefone,),
            ).fetchone()

            if row:
                nome_atual = row["nome"]
                if nome and nome != nome_atual:
                    conn.execute(
                        "UPDATE clientes SET nome = ? WHERE id = ?",
                        (nome, row["id"]),
                    )
                    nome_atual = nome
                return Cliente(id=row["id"], telefone=row["telefone"], nome=nome_atual)

            cursor = conn.execute(
                "INSERT INTO clientes (telefone, nome) VALUES (?, ?)",
                (telefone, nome),
            )
            return Cliente(id=cursor.lastrowid, telefone=telefone, nome=nome)

    def obter_ou_criar_sessao_ativa(self, cliente_id: int) -> Sessao:
        """Retorna a sessão ativa do cliente ou inicia uma nova no estado 'INICIO'."""
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT id, cliente_id, estado_atual, ativa, transbordo_humano
                FROM sessoes
                WHERE cliente_id = ? AND ativa = 1
                ORDER BY id DESC
                LIMIT 1
                """,
                (cliente_id,),
            ).fetchone()

            if row:
                return Sessao(
                    id=row["id"],
                    cliente_id=row["cliente_id"],
                    estado_atual=row["estado_atual"],
                    ativa=bool(row["ativa"]),
                    transbordo_humano=bool(row["transbordo_humano"]),
                )

            cursor = conn.execute(
                "INSERT INTO sessoes (cliente_id, estado_atual) VALUES (?, 'INICIO')",
                (cliente_id,),
            )
            return Sessao(id=cursor.lastrowid, cliente_id=cliente_id)

    def atualizar_sessao(
        self,
        sessao_id: int,
        estado_atual: str,
        ativa: bool = True,
        transbordo_humano: bool = False,
    ) -> None:
        """Atualiza o estado atual e status da sessão no banco."""
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                UPDATE sessoes
                SET estado_atual = ?,
                    ativa = ?,
                    transbordo_humano = ?,
                    atualizado_em = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (estado_atual, int(ativa), int(transbordo_humano), sessao_id),
            )

    def registrar_mensagem(self, sessao_id: int, remetente: str, conteudo: str) -> None:
        """Salva uma mensagem ('USUARIO' ou 'BOT') vinculada à sessão."""
        with get_connection(self.db_path) as conn:
            conn.execute(
                "INSERT INTO mensagens (sessao_id, remetente, conteudo) VALUES (?, ?, ?)",
                (sessao_id, remetente, conteudo),
            )

    def listar_historico_por_telefone(self, telefone: str) -> list[dict]:
        """Retorna o histórico completo de mensagens de um cliente via JOIN SQL."""
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT
                    s.id AS sessao_id,
                    s.estado_atual,
                    m.remetente,
                    m.conteudo,
                    m.criado_em
                FROM mensagens m
                INNER JOIN sessoes s ON s.id = m.sessao_id
                INNER JOIN clientes c ON c.id = s.cliente_id
                WHERE c.telefone = ?
                ORDER BY m.id ASC
                """,
                (telefone,),
            ).fetchall()

            return [dict(row) for row in rows]

    def obter_metricas(self) -> dict:
        """Calcula métricas analíticas de atendimento usando agregações SQL."""
        with get_connection(self.db_path) as conn:
            resumo = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_sessoes,
                    SUM(CASE WHEN ativa = 1 THEN 1 ELSE 0 END) AS sessoes_ativas,
                    SUM(CASE WHEN transbordo_humano = 1 THEN 1 ELSE 0 END) AS total_transbordos
                FROM sessoes
                """
            ).fetchone()

            total_clientes = conn.execute("SELECT COUNT(*) FROM clientes").fetchone()[0]
            total_mensagens = conn.execute("SELECT COUNT(*) FROM mensagens").fetchone()[0]

            estados_rows = conn.execute(
                """
                SELECT estado_atual, COUNT(*) AS quantidade
                FROM sessoes
                GROUP BY estado_atual
                ORDER BY quantidade DESC
                """
            ).fetchall()

        total_sessoes = resumo["total_sessoes"] or 0
        total_transbordos = resumo["total_transbordos"] or 0
        sessoes_ativas = resumo["sessoes_ativas"] or 0

        taxa_retencao = (
            round(((total_sessoes - total_transbordos) / total_sessoes) * 100, 2)
            if total_sessoes > 0
            else 0.0
        )

        return {
            "total_clientes": total_clientes,
            "total_sessoes": total_sessoes,
            "sessoes_ativas": sessoes_ativas,
            "total_transbordos_humano": total_transbordos,
            "total_mensagens": total_mensagens,
            "taxa_retencao_bot_percentual": taxa_retencao,
            "sessoes_por_estado": {
                row["estado_atual"]: row["quantidade"] for row in estados_rows
            },
        }
