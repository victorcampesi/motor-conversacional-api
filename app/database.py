"""Módulo responsável pela conexão e inicialização do banco de dados SQLite."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "atendimento.db"


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Abre uma conexão com o SQLite configurada para retornar linhas como dicionários."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    """Cria as tabelas iniciais do motor conversacional caso ainda não existam."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telefone TEXT NOT NULL UNIQUE,
                nome TEXT,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS sessoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id INTEGER NOT NULL,
                estado_atual TEXT NOT NULL DEFAULT 'INICIO',
                ativa INTEGER NOT NULL DEFAULT 1,
                transbordo_humano INTEGER NOT NULL DEFAULT 0,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (cliente_id) REFERENCES clientes (id)
            );

            CREATE TABLE IF NOT EXISTS mensagens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sessao_id INTEGER NOT NULL,
                remetente TEXT NOT NULL CHECK (remetente IN ('USUARIO', 'BOT')),
                conteudo TEXT NOT NULL,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (sessao_id) REFERENCES sessoes (id)
            );
            """
        )


if __name__ == "__main__":
    init_db()
    print(f"Banco de dados inicializado com sucesso em: {DB_PATH}")
