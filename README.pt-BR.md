# FilaFácil Logística — Gestão de Coletas (CLI)

🇺🇸 [English](README.md) · 🇧🇷 **Português**

> Projeto do case **"Banco de Dados Básico"** da Escola Mundo Dev.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.x-red)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-e92063)
![pytest](https://img.shields.io/badge/tests-pytest-0a9edc)

## Visão geral

A FilaFácil Logística cresceu, e o arquivo JSON local deixou de ser suficiente: o volume de solicitações aumentou, e os atendentes passaram a precisar consultar, atualizar e remover registros de coleta com segurança e com filtros estruturados.

Este projeto substitui o armazenamento em JSON por um **banco de dados relacional acessado por um ORM**, disponível em um **menu interativo no terminal**. O escopo é propositalmente pequeno (uma tabela, banco local, sem camada web), mas o projeto foi construído com hábitos de produção: arquitetura em camadas, validação em profundidade, máquina de estados explícita para o status, testes automatizados e logs estruturados.

## Funcionalidades

| Funcionalidade | Detalhes |
|---|---|
| **Cadastrar coleta** | Campos obrigatórios validados; valores vazios ou só com espaços são recusados; a quantidade de pacotes deve ser um inteiro positivo |
| **Listar coletas** | Ordenação por ID ou por data de criação (com desempate determinístico pelo ID) |
| **Filtrar coletas** | Por status, prioridade e/ou nome do cliente (sem diferenciar maiúsculas, busca parcial); os filtros podem ser combinados |
| **Atualizar status** | Segue uma máquina de estados; o menu só oferece as transições válidas |
| **Remover coleta** | Confirma que o registro existe e pede confirmação (`[s/N]`, padrão *não*) antes de remover |
| **Logs estruturados** | Uma linha JSON por evento de negócio, sem dados pessoais |
| **Testes automatizados** | 50 testes: de unidade (sem banco) + de integração (PostgreSQL real) |

## Arquitetura

```mermaid
flowchart TD
    M["main.py<br/><i>composition root</i>"] --> C
    C["Controller<br/><i>menu no terminal, leitura da entrada, formatação da saída</i>"] --> S
    S["Service<br/><i>regras de negócio, validação Pydantic, máquina de estados</i>"] --> R
    R["Repository<br/><i>a única camada que acessa o banco</i>"] --> DB[("PostgreSQL 16")]
```

| Camada | Responsabilidade | NÃO pode |
|---|---|---|
| **Controller** (`app/controller`) | Ler a entrada, converter o mínimo, chamar o service, formatar a saída, manter o menu vivo em caso de erro | Importar SQLAlchemy ou o repository; validar regras de negócio |
| **Service** (`app/service`) | Validar a entrada (Pydantic), aplicar as transições de status, transformar "não encontrado" em erro de domínio, devolver DTOs | Importar SQLAlchemy; imprimir ou ler do terminal |
| **Repository** (`app/repository`) | Montar as consultas com o ORM, gerenciar uma transação por operação | Validar regras de negócio ou mostrar mensagens |
| **Models** (`app/models`) | Mapeamento da tabela, tipos das colunas, constraints, índices | — |

Como o service não conhece o terminal, o mesmo núcleo pode, no futuro, ser exposto por uma API REST ou como ferramenta de um agente de IA, sem alterações.

### Fluxo de status

```mermaid
stateDiagram-v2
    [*] --> pendente
    pendente --> em_rota
    pendente --> cancelada
    em_rota --> coletada
    em_rota --> cancelada
    coletada --> [*]
    cancelada --> [*]
```

`coletada` e `cancelada` são estados finais. Mudar uma coleta para o status em que ela já está é uma operação idempotente (sem erro e sem atualização no banco).

### Modelo de dados

Tabela única `coletas`:

| Coluna | Tipo | Regras |
|---|---|---|
| `id` | `INTEGER` identity | Chave primária, gerada pelo banco |
| `nome_cliente` | `VARCHAR(120)` | Não nulo, não vazio (CHECK), com índice |
| `endereco` | `VARCHAR(255)` | Não nulo, não vazio (CHECK) |
| `quantidade_pacotes` | `INTEGER` | Não nulo, `> 0` (CHECK) |
| `prioridade` | `VARCHAR(20)` | Um de `baixa`, `media`, `alta` (CHECK), com índice |
| `status` | `VARCHAR(20)` | Um de `pendente`, `em_rota`, `coletada`, `cancelada` (CHECK); padrão `pendente`; com índice |
| `criado_em` | `TIMESTAMPTZ` | Padrão `now()`, gravado em UTC, com índice |

## Tecnologias

| Finalidade | Ferramenta |
|---|---|
| Linguagem | Python 3.12 |
| Banco de dados | PostgreSQL 16 (imagem Docker `pgvector/pgvector:pg16`) |
| ORM | SQLAlchemy 2.x (mapeamento declarativo tipado com `Mapped[...]`) |
| Driver do banco | psycopg 3 |
| Validação | Pydantic v2 |
| Configuração | python-dotenv (arquivo `.env`) |
| Testes | pytest |
| Containers | Docker Compose |

## Como executar

### Pré-requisitos

- Python 3.12 ou superior
- Docker Desktop (Windows/macOS) ou Docker Engine (Linux)
- Git

### 1. Clonar o repositório

```bash
git clone https://github.com/renatoalmeidagomes/filafacil-logistica.git
cd filafacil-logistica
```

### 2. Criar e ativar o ambiente virtual

```bash
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate
```

### 3. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 4. Configurar as variáveis de ambiente

```bash
# Windows
copy .env.example .env
# Linux / macOS
cp .env.example .env
```

Edite o `.env` e defina uma senha. A mesma senha aparece em `POSTGRES_PASSWORD` e dentro da `DATABASE_URL`.

> **Caracteres especiais na senha:** dentro da `DATABASE_URL`, caracteres como `@`, `:` ou `/` precisam de URL encoding (por exemplo, `@` → `%40`). Gere o valor codificado com:
> `python -c "from urllib.parse import quote; print(quote('sua_senha', safe=''))"`
> Mantenha a senha **original** em `POSTGRES_PASSWORD`.

| Variável | Finalidade |
|---|---|
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_PORT` | Usadas pelo Docker Compose para criar o banco |
| `DATABASE_URL` | String de conexão usada pela aplicação |
| `TEST_DATABASE_URL` | Banco separado usado pelos testes de integração (o nome precisa conter `test`) |
| `LOG_LEVEL` | `INFO` (padrão) ou `DEBUG` |

### 5. Subir o banco de dados

```bash
docker compose up -d
docker compose ps        # aguarde o status "healthy"
```

Se a porta 5432 já estiver em uso na sua máquina, troque `POSTGRES_PORT` e a porta dentro da `DATABASE_URL` para `5433`.

### 6. Executar a aplicação

```bash
python main.py
```

As tabelas são criadas automaticamente na inicialização (a operação é idempotente).

## Uso

```text
=== FilaFácil Logística · Gestão de Coletas ===

  1. Cadastrar coleta
  2. Listar coletas
  3. Filtrar coletas
  4. Atualizar status
  5. Remover coleta
  0. Sair
```

Exemplo de listagem:

```text
  ID  CLIENTE                ENDEREÇO                  PCT  PRIORIDADE STATUS     CRIADO EM
--------------------------------------------------------------------------------------------------
   1  RENATO ALMEIDA GOMES   AV JOVIANO NAVES, 456    1500  media      em_rota    26/11/2026 22:20
   2  LAINE ALVES ALMEIDA    RUA TRAZIBULO JAZON, 522 2500  alta       em_rota    26/11/2026 22:21
   3  LIVIA FIGUEIREDO       RUA ADEMAR AMARAL DA SIL 3000  alta       pendente   26/11/2026 22:22
```

Os dados persistem entre execuções: feche o menu com `0`, rode `python main.py` de novo e liste.

## Executando os testes

Crie o banco de testes uma única vez:

```bash
docker compose exec db createdb -U filafacil filafacil_test
```

Acrescente a `TEST_DATABASE_URL` ao seu `.env` (veja o `.env.example`) e rode:

```bash
python -m pytest              # todos os testes
python -m pytest -v           # uma linha por teste
python -m pytest tests/test_service.py   # só os de unidade (não precisa de banco)
```

| Suíte | Arquivo | O que cobre | Banco |
|---|---|---|---|
| Unidade | `tests/test_service.py` | Validação, as 12 transições de status, idempotência, erros de "não encontrado", filtros, eventos de log | Não (repository falso em memória) |
| Integração | `tests/test_repository.py` | Persistência, valores padrão gerados pelo banco, retornos do CRUD, filtros (inclusive o escape do `%`), constraints CHECK | Sim (`filafacil_test`) |

Uma trava de segurança no `tests/conftest.py` impede a execução se a `TEST_DATABASE_URL` não apontar para um banco com `test` no nome, porque cada teste de integração esvazia a tabela.

## Logs

A aplicação grava **logs estruturados em JSON** (um evento por linha) em `logs/filafacil.log`, com rotação a cada 1 MB (3 arquivos antigos mantidos). O terminal continua limpo para o usuário.

```json
{"ts": "2026-11-28T18:03:32.169+00:00", "nivel": "INFO", "logger": "app.service.coleta_service", "evento": "status_atualizado", "coleta_id": 7, "de": "pendente", "para": "cancelada"}
```

| Evento | Nível | Campos de contexto |
|---|---|---|
| `aplicacao_iniciada` / `aplicacao_encerrada` | INFO | — |
| `coleta_cadastrada` | INFO | `coleta_id`, `prioridade` |
| `status_atualizado` | INFO | `coleta_id`, `de`, `para` |
| `coleta_removida` | INFO | `coleta_id` |
| `cadastro_recusado` | WARNING | `campos` (só os nomes dos campos) |
| `transicao_recusada` | WARNING | `coleta_id`, `de`, `para` |
| `coleta_nao_encontrada` | WARNING | `coleta_id`, `acao` |
| `erro_inesperado` | ERROR | `opcao`, traceback completo |
| `repo_operacao` | DEBUG | `operacao`, `duracao_ms`, `sucesso` |

**Nenhum dado pessoal é registrado** (nomes e endereços de clientes nunca aparecem; só IDs e nomes de campos). Um teste de unidade garante essa regra.

Consultar o log no PowerShell:

```powershell
Get-Content logs\filafacil.log | ForEach-Object { $_ | ConvertFrom-Json } |
    Where-Object nivel -eq "WARNING" | Group-Object evento | Select-Object Count, Name
```

## Estrutura do projeto

```text
filafacil-logistica/
├── app/
│   ├── config.py               # lê as variáveis de ambiente (fail fast)
│   ├── database.py             # engine, fábrica de sessões, context manager de commit/rollback
│   ├── logging_config.py       # formatador JSON + handler de arquivo com rotação
│   ├── models/                 # modelo SQLAlchemy, enums, base declarativa
│   ├── repository/             # ColetaRepository (único acesso ao banco)
│   ├── service/                # ColetaService, schemas Pydantic, exceções de domínio
│   └── controller/             # menu no terminal
├── scripts/                    # demos de aprendizado (smoke test, sessão, repository, service)
├── tests/                      # fakes, fixtures, testes de unidade e de integração
├── main.py                     # composition root / ponto de entrada
├── docker-compose.yml
├── requirements.txt
├── pytest.ini
└── .env.example
```

## Decisões técnicas

| # | Decisão | Por quê | Custo (trade-off) |
|---|---|---|---|
| 1 | **PostgreSQL em Docker** (imagem com `pgvector`) em vez de SQLite | É o mesmo banco usado em sistemas de produção; a extensão `pgvector` fica disponível para uma futura busca semântica, sem trocar a infraestrutura | Exige Docker |
| 2 | **Enums gravados como `VARCHAR` + `CHECK`** (e não `ENUM` nativo), guardando o valor (`'alta'`) | Mais fácil de evoluir que um `ALTER TYPE`; portável; legível em SQL | Ocupa um pouco mais de espaço |
| 3 | **Validação em duas camadas**: Pydantic no service + constraints `NOT NULL`/`CHECK` no banco | Mensagens amigáveis para o usuário, e uma última linha de defesa contra qualquer cliente que pule o service | As regras existem em dois lugares |
| 4 | **Uma transação por operação do repository**, com `expire_on_commit=False` | Sessões curtas; os objetos continuam legíveis depois que a sessão fecha | Operações de várias etapas não são atômicas como um todo |
| 5 | **Máquina de estados explícita** (dicionário `TRANSICOES`) | As regras ficam em um só lugar, fáceis de testar de forma exaustiva e de alterar | — |
| 6 | **Datas como `TIMESTAMPTZ` (UTC)**, convertidas para o horário local só na exibição | Instantes sem ambiguidade, independentemente do fuso horário | A camada de exibição precisa converter |
| 7 | **Schemas Pydantic com `extra="forbid"`** e DTOs na saída | Campos desconhecidos são recusados; as camadas de cima nunca manipulam entidades do ORM; o schema exporta um JSON Schema válido | Código de conversão entre as camadas |
| 8 | **Repository falso nos testes de unidade + banco real nos testes de integração** | Retorno rápido sobre as regras de negócio, mais a verificação real do comportamento do SQL | O fake precisa seguir o mesmo contrato do real |
| 9 | **Logs estruturados em JSON sem dados pessoais** | Consultáveis por ferramentas (CloudWatch Logs Insights, Grafana Loki); em conformidade com a LGPD | Menos legíveis para humanos que texto puro |

## Escopo e limitações conhecidas

Fora do escopo por definição (requisitos do case): interface web, API, autenticação, múltiplas tabelas e joins.

Limitações conhecidas:

- **Evolução do schema** usa o `create_all`, que cria as tabelas que faltam mas não altera as existentes. Um ambiente real usaria migrations (Alembic).
- **Atualizações de status simultâneas**: a validação e a atualização acontecem em transações separadas (*check-then-act*). Duas atualizações ao mesmo tempo podem entrar em condição de corrida; `SELECT ... FOR UPDATE` ou um lock otimista resolveriam.
- **A busca por nome** usa `ILIKE '%termo%'`, que não aproveita um índice B-tree. Em escala, seria necessário um índice de trigramas (`pg_trgm`).

## Próximos passos

- Expor o mesmo service por um adaptador **FastAPI**
- Adicionar migrations com **Alembic**
- Publicar eventos de domínio com o **padrão Outbox**
- Usar o `ColetaCreate.model_json_schema()` como **definição de ferramenta para um agente LLM**
- Substituir o decorator de medição por spans do **OpenTelemetry** e montar dashboards no Grafana

## Licença

Distribuído sob a Licença MIT. Veja o arquivo [LICENSE](LICENSE).

## Autor

**Renato Almeida Gomes** — Backend Software Engineer (Python · TypeScript · AWS) · building GenAI & AI Agents

[LinkedIn](https://www.linkedin.com/in/renato-almeida-gomes-21bbb6111/) · [GitHub](https://github.com/renatoalmeidagomes)
