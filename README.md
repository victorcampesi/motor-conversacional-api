# Motor Conversacional API

Backend em **Python** para gerenciamento de fluxos conversacionais (chatbot), persistência de histórico em **SQL (SQLite)**, integração com **APIs REST** externas e métricas de atendimento.

Projeto desenvolvido com foco em boas práticas de Engenharia de Software: Programação Orientada a Objetos (POO), SQL puro, arquitetura em camadas e testes automatizados.

## Tecnologias

- **Python 3** (POO, Type Hints)
- **FastAPI** (API REST + documentação automática via Swagger)
- **SQLite** (banco de dados relacional com SQL puro)
- **httpx** (consumo de APIs externas, como ViaCEP)
- **pytest** (testes automatizados)

## Estrutura do Projeto

```text
motor-conversacional-api/
├── app/
│   ├── __init__.py
│   └── database.py      # Conexão e criação das tabelas SQLite
├── tests/               # Testes automatizados (em breve)
├── .gitignore
├── requirements.txt
└── README.md
```

## Como executar localmente

1. Crie e ative o ambiente virtual:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Instale as dependências:
   ```powershell
   pip install -r requirements.txt
   ```

3. Inicialize o banco de dados SQLite:
   ```powershell
   python -m app.database
   ```
