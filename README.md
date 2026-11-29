# Motor Conversacional API

Backend em **Python** para orquestração de fluxos conversacionais (chatbot), persistência de histórico em **SQL (SQLite)**, integração com **APIs REST** externas e geração de **métricas analíticas** de atendimento.

O projeto foi estruturado em camadas (Domínio, Repositório SQL, Integrações, Motor de Estados e API REST) aplicando Programação Orientada a Objetos (POO), injeção de dependência e testes automatizados.

---

## Tecnologias Utilizadas

- **Python 3** — POO (`@dataclass`), Type Hints e gerenciamento de contexto (`@contextmanager`)
- **FastAPI + Uvicorn** — API REST com validação Pydantic e documentação automática (Swagger UI)
- **SQLite (`sqlite3`)** — Banco relacional com SQL puro (`JOIN`, `COUNT`, `SUM`, `GROUP BY`, `FOREIGN KEY`)
- **httpx** — Consumo da API pública **ViaCEP** para consulta de endereços em tempo real
- **pytest** — Testes unitários (com stub offline e banco isolado) e testes de integração da API

---

## Arquitetura e Estrutura de Pastas

```text
motor-conversacional-api/
├── app/
│   ├── __init__.py
│   ├── database.py      # Conexão SQLite e criação das tabelas (clientes, sessoes, mensagens)
│   ├── models.py        # Entidades de domínio em POO (Cliente, Sessao, Mensagem)
│   ├── repository.py    # Camada Repository com queries SQL puras e métricas analíticas
│   ├── integrations.py  # Cliente ViaCepClient para integração externa via httpx
│   ├── engine.py        # MotorAtendimento (máquina de estados) + simulador de terminal
│   ├── schemas.py       # DTOs Pydantic para validação de entrada e saída na API
│   └── main.py          # Endpoints FastAPI (/health, /mensagem, /sessoes, /metricas)
├── tests/
│   ├── test_engine.py   # Testes do fluxo conversacional e consultas SQL
│   └── test_api.py      # Testes de integração dos endpoints REST
├── pytest.ini
├── requirements.txt
└── README.md
```

---

## Fluxo da Máquina de Estados

```text
INICIO ──▶ MENU ──▶ AGUARDANDO_CEP (consulta ViaCEP) ──▶ MENU
             │
             ├──▶ TRANSFERIDO_HUMANO (marca transbordo_humano = 1)
             └──▶ ENCERRADO (finaliza sessão)
```

---

## Como Executar Localmente

### 1. Clonar e configurar o ambiente virtual
```powershell
git clone https://github.com/victorcampesi/motor-conversacional-api.git
cd motor-conversacional-api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Subir a API REST (recomendado)
```powershell
uvicorn app.main:app --reload
```
Acesse a documentação interativa (Swagger UI) no navegador:  
`http://127.0.0.1:8000/docs`

### 3. Ou testar pelo simulador no terminal
```powershell
python -m app.engine
```

### 4. Rodar os testes automatizados
```powershell
pytest -v
```

---

## Exemplos de Uso da API

### `POST /mensagem`
**Requisição:**
```json
{
  "telefone": "31999990000",
  "texto": "Oi",
  "nome": "Maria"
}
```

**Resposta (`200 OK`):**
```json
{
  "sessao_id": 1,
  "estado_atual": "MENU",
  "ativa": true,
  "transbordo_humano": false,
  "resposta": "Olá, Maria! Como posso ajudar hoje?\n1 - Consultar endereço e prazo por CEP\n2 - Falar com atendente humano\n3 - Encerrar atendimento"
}
```

### `GET /metricas`
**Resposta (`200 OK`):**
```json
{
  "total_clientes": 2,
  "total_sessoes": 2,
  "sessoes_ativas": 0,
  "total_transbordos_humano": 1,
  "total_mensagens": 8,
  "taxa_retencao_bot_percentual": 50.0,
  "sessoes_por_estado": {
    "TRANSFERIDO_HUMANO": 1,
    "ENCERRADO": 1
  }
}
```
