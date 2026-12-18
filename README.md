# Predictive Maintenance Intelligence

Plataforma de manutenção preditiva que integra telemetria industrial via MQTT,
engenharia de dados e Machine Learning para estimar risco de falha e vida útil
restante de equipamentos eletromecânicos.

> Princípio de desenvolvimento: nenhum componente entra no projeto sem uma
> estratégia de testes correspondente.

## Problem Statement

Indústrias que dependem de equipamentos eletromecânicos enfrentam desafios
relacionados à disponibilidade operacional, custos de manutenção e ocorrência de
falhas inesperadas.

Estratégias tradicionais de manutenção corretiva e preventiva nem sempre permitem
identificar antecipadamente condições de degradação dos equipamentos. Além disso,
embora sensores industriais produzam grandes volumes de dados operacionais, essas
informações frequentemente não são exploradas de maneira integrada para apoiar
decisões preditivas.

O **Predictive Maintenance Intelligence** propõe uma plataforma inteligente de
manutenção preditiva capaz de integrar aquisição de telemetria industrial via
MQTT, engenharia e processamento de dados, análise histórica e modelos de Machine
Learning.

A plataforma deverá monitorar variáveis operacionais, identificar comportamentos
anormais, estimar a vida útil restante (RUL) dos equipamentos e produzir
indicadores de risco que auxiliem as equipes de manutenção na priorização de
inspeções e intervenções.

O objetivo é demonstrar como a integração entre Internet das Coisas (IoT),
Engenharia de Dados, Machine Learning e Engenharia de Software pode transformar
dados industriais em informações acionáveis, contribuindo para a redução de
paradas não planejadas, o aumento da disponibilidade operacional e a melhoria da
eficiência dos processos de manutenção.

### Objetivo geral

Projetar, desenvolver e validar uma plataforma de manutenção preditiva baseada em
dados de sensores industriais e técnicas de Machine Learning, cobrindo todo o
ciclo de vida da solução, desde a aquisição dos dados até a disponibilização e o
monitoramento dos modelos em produção.

### Objetivos específicos

- Implementar aquisição de telemetria industrial por MQTT.
- Desenvolver uma arquitetura de ingestão e processamento de dados.
- Construir uma base histórica de dados operacionais e eventos de manutenção.
- Desenvolver modelos de classificação, regressão, séries temporais e detecção de anomalias.
- Implementar rastreamento, versionamento e avaliação de experimentos.
- Disponibilizar previsões por meio de APIs.
- Implementar testes automatizados e pipelines de CI/CD.
- Monitorar infraestrutura, qualidade dos dados e desempenho dos modelos.
- Avaliar a eficácia da solução por meio de experimentos reproduzíveis.

### Resultado esperado

Uma plataforma funcional, testável, observável e evolutiva, capaz de demonstrar
práticas profissionais de IoT Engineering, Data Engineering, Machine Learning
Engineering, MLOps e Software Engineering.

### Requisitos

Atores, requisitos funcionais e não funcionais, casos de uso, regras de negócio,
critérios de aceitação do MVP e rastreabilidade:
[SRS-001](docs/requirements/SRS-001.md).

## Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.12 |
| Dependências | uv |
| Backend | FastAPI |
| Banco de dados | PostgreSQL |
| Testes | Pytest, Playwright, Coverage.py, Allure |
| Qualidade | Ruff, MyPy |
| Segurança | Bandit, pip-audit |
| Containers / CI | Docker, GitHub Actions |

## Começando

```bash
uv sync                          # cria .venv e instala dependências
cp .env.example .env             # configuração local (API e banco)
docker compose up -d postgres --wait
uv run uvicorn predictive_maintenance.main:app --reload
```

Acesse `http://127.0.0.1:8000/health` e a documentação em `http://127.0.0.1:8000/docs`.

## Docker

```bash
docker compose up -d --build --wait   # PostgreSQL + API, esperando os health checks
uv run pytest -m container            # smoke tests contra a API em container
uv run pytest -m integration          # testes de integração contra o PostgreSQL
docker compose down                   # mantém os dados (use -v para apagá-los)
```

| Serviço | Imagem | Porta no host | Health check |
|---|---|---|---|
| `postgres` | `postgres:17-alpine` | `5433` (`PMI_DATABASE_PORT`) | `pg_isready` |
| `api` | build local | `8000` (`PMI_API_PORT`) | `GET /health` |

- Os dados do PostgreSQL ficam no volume `postgres-data` e sobrevivem a
  `docker compose down`.
- A API só inicia depois que o PostgreSQL está saudável.
- A porta 5433 evita conflito com um PostgreSQL instalado localmente na 5432.
- A imagem da API é multi-stage (dependências instaladas com `uv`), roda como
  usuário sem privilégios e com sistema de arquivos somente leitura.

### Health checks da API

| Endpoint | Tipo | Verifica | Falha |
|---|---|---|---|
| `GET /health` | liveness | o processo está no ar | — |
| `GET /health/ready` | readiness | o PostgreSQL aceita conexões | `503` |

O liveness não consulta o banco: uma queda do PostgreSQL deixa a API "não pronta",
mas não faz o container ser reiniciado.

## API

Documentação interativa em `/docs` (OpenAPI em `/openapi.json`).

| Método | Rota | Descrição | Erros |
|---|---|---|---|
| `POST` | `/api/v1/equipment` | Cadastra equipamento (status inicial `active`); retorna `201` + `Location` | `409` tag já existe · `422` dados inválidos |
| `GET` | `/api/v1/equipment?status=` | Lista ordenada por tag, com filtro opcional de status | `422` status inválido |
| `GET` | `/api/v1/equipment/{id}` | Consulta um equipamento | `404` |
| `PATCH` | `/api/v1/equipment/{id}` | Altera nome, criticidade, localização ou data de instalação (`null` limpa os opcionais) | `404` · `422` |
| `PUT` | `/api/v1/equipment/{id}/status` | Muda o status (`active`, `under_maintenance`, `inactive`, `decommissioned`) | `404` · `409` transição inválida |

Não há `DELETE`: um equipamento é desativado (`decommissioned`), o que é definitivo
e o torna somente leitura, preservando o histórico (RN-010).

```bash
curl -X POST localhost:8000/api/v1/equipment -H 'Content-Type: application/json' \
  -d '{"tag": "MTR-001", "name": "Main conveyor motor", "equipment_type": "motor"}'
```

## Banco de dados e migrações

O schema é versionado com **Alembic**. As migrações ficam em
`src/predictive_maintenance/infrastructure/database/migrations/` e são aplicadas
automaticamente pelo serviço `migrate` do Compose antes de a API iniciar.

```bash
uv run alembic upgrade head                                   # aplica no banco do .env
uv run alembic revision --autogenerate -m "add sensor table"  # nova migração a partir dos modelos
uv run alembic downgrade -1                                   # desfaz a última
```

Toda migração gerada deve ser revisada antes do commit. O teste
`test_orm_models_match_migrations` falha se um modelo ORM mudar sem migração.

## Verificações de qualidade

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src/
uv run pytest                                   # rápido: unit, API, arquitetura (sem banco)
uv run pytest -m "not container" --cov          # completo com PostgreSQL (como no CI)
uv run bandit -r src
uv run pip-audit --skip-editable
```

Os testes de integração usam um banco separado (`predictive_maintenance_test`),
criado automaticamente, e desfazem cada teste com rollback.

## Arquitetura

Monólito modular com Arquitetura Hexagonal (Ports and Adapters). As dependências
apontam para dentro: `adapters`/`infrastructure` → `application` → `domain`.
Um teste de arquitetura impede que o domínio dependa de frameworks.

```
src/predictive_maintenance/   código da aplicação
  domain/equipment/           entidade Equipment, regras e port de repositório
  application/                casos de uso e port de Unit of Work (transações)
  adapters/api/               rotas, schemas e tradução de erros HTTP (FastAPI)
  infrastructure/
    config.py                 configuração (PMI_*)
    database/                 engine, modelos ORM, migrações Alembic
    repositories/             implementações SQLAlchemy dos ports
  main.py                     composition root
tests/                        testes organizados por tipo
  unit/ api/ architecture/ integration/ data_quality/ model/ performance/ security/ e2e/
docs/                         arquitetura e ADRs
artifacts/                    artefatos locais (não versionados)
.github/workflows/            pipelines de CI e segurança
```

A camada `ml/` será criada junto com seus primeiros componentes. Veja [docs/architecture.md](docs/architecture.md) e as decisões em
[docs/adr](docs/adr/README.md).
