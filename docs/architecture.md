# Arquitetura de referência

**Monólito modular + Arquitetura Hexagonal (Ports and Adapters)**, com princípios
de Clean Architecture e SOLID. Integrações por REST, banco de dados e MQTT.
Evolução para microsserviços somente quando justificada.

Decisões detalhadas: [docs/adr](adr/README.md).

## Camadas

```
            ┌──────────────────────────────────────────────┐
 Adapters   │  FastAPI · MQTT · CSV/Datasets · Simuladores │  entrada de dados
            └──────────────────────┬───────────────────────┘
            ┌──────────────────────▼───────────────────────┐
Application │  Use Cases · Services · Orchestration        │  coordena ingestão,
            └──────────────────────┬───────────────────────┘  treino e inferência
            ┌──────────────────────▼───────────────────────┐
   Domain   │  Equipment · Telemetry · Prediction ·        │  regras de negócio,
            │  Maintenance · Ports (interfaces)            │  sem frameworks
            └──────────────────────▲───────────────────────┘
            ┌──────────────────────┴───────────────────────┐
Infrastructure│ PostgreSQL · SQLAlchemy · MLflow ·         │  implementa os ports
            │  Model Storage · MQTT · Configuração         │
            └──────────────────────────────────────────────┘

Transversal: Pytest · CI/CD · Docker · Grafana · Prometheus · Logs · Segurança
```

**Regra de dependência:** as dependências apontam para dentro. O domínio não
depende de FastAPI, PostgreSQL ou scikit-learn; a aplicação não depende de
adapters nem de infraestrutura. A infraestrutura implementa interfaces (*ports*)
definidas no domínio. `main.py` é o *composition root* que conecta tudo.

A regra é verificada a cada execução de testes em
[tests/architecture/test_layer_dependencies.py](../tests/architecture/test_layer_dependencies.py).

## Persistência

- **Entidades de domínio ≠ modelos ORM.** `Equipment` é um `dataclass` puro;
  `EquipmentModel` é o mapeamento SQLAlchemy. O repositório converte entre os dois,
  então o domínio não conhece o banco.
- **Port no domínio, implementação na infraestrutura.** `EquipmentRepository` é um
  `Protocol` em `domain/equipment/repository.py`; `SqlAlchemyEquipmentRepository`
  o implementa.
- **Quem chama controla a transação.** O repositório faz `flush`, nunca `commit`.
  Uma violação de unicidade usa savepoint e não invalida a transação do chamador.
- **Unit of Work = fronteira da transação.** Cada caso de uso abre uma
  `UnitOfWork` (port na camada de aplicação, implementada com uma sessão
  SQLAlchemy) e só confirma com `commit()`. Sair do bloco sem commit, ou por
  exceção, desfaz tudo — uma requisição rejeitada nunca deixa escrita parcial.

## Estratégia de testes por camada

| Camada | Suíte | Banco | Dublês |
|---|---|---|---|
| Domínio | `tests/unit/test_equipment_entity.py` | não | — |
| Aplicação | `tests/unit/test_equipment_service.py` | não | `tests/support/fakes.py` (repositório e UoW em memória, com semântica de commit) |
| Adapter HTTP | `tests/api/` | não | mesmos dublês, via `dependency_overrides` |
| Persistência e transações | `tests/integration/test_equipment_repository.py`, `test_unit_of_work.py`, `test_migrations.py` | PostgreSQL de teste | — |
| HTTP → banco | `tests/integration/test_equipment_api.py` | PostgreSQL de teste | só a fábrica de sessões é trocada |
| Ponta a ponta | `tests/e2e/` (`-m container`) | stack do Compose | — |

Nos testes de integração, todas as sessões ficam presas a uma transação externa
desfeita ao fim de cada teste: o código testado faz `commit()` normalmente (que
libera um savepoint), e nenhum dado sobrevive ao teste.
- **Integridade também no banco.** Enums são gravados como `VARCHAR` com `CHECK`;
  tag tem `UNIQUE`; nomes de constraints seguem uma convenção fixa (`uq_`, `ck_`,
  `ix_`, `pk_`) para que as migrações sejam previsíveis.

## Módulos de negócio

| Módulo | Responsabilidade |
|---|---|
| Equipment Management | Cadastro e gestão dos equipamentos |
| Data Ingestion | Recebimento de telemetria |
| Data Processing | Limpeza e transformação |
| Feature Engineering | Construção das variáveis de ML |
| Model Management | Treinamento e versionamento |
| Prediction Engine | Inferência e estimativa de RUL |
| Alert Management | Alertas e riscos de falha |
| Monitoring | Monitoramento técnico e de modelos |

## Fluxo de uma previsão de falha

1. **Recepção:** o sensor envia telemetria via MQTT ou HTTP (adapter).
2. **Validação:** formato, campos obrigatórios e limites de qualidade.
3. **Persistência:** registro no PostgreSQL (infraestrutura, via port de repositório).
4. **Feature engineering:** cálculo de indicadores e variáveis do modelo (`ml/`).
5. **Inferência:** o modelo estima risco de falha e vida útil restante (RUL).
6. **Decisão:** classificação do risco e regras de geração de alertas (domínio).
7. **Monitoramento:** previsões, latência, erros, qualidade dos dados e comportamento do modelo.

## Estrutura-alvo de diretórios

As pastas são introduzidas progressivamente, quando o primeiro componente real
de cada uma é criado. Nada é criado vazio por antecipação.

```
src/predictive_maintenance/
  domain/          equipment · telemetry · prediction · maintenance
  application/     ingestion · prediction · training · monitoring
  infrastructure/  database · messaging · mlflow · repositories · model_storage
  adapters/        api · mqtt · datasets
  ml/              preprocessing · features · training · evaluation · inference
  main.py
tests/             unit · integration · contract · api · architecture · model ·
                   data_quality · performance · e2e
data/              raw · interim · processed
models/ notebooks/ docs/ infrastructure/ scripts/
Dockerfile · compose.yaml
```

## Stack por camada

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.12 |
| API | FastAPI + Pydantic |
| ORM / Migrações | SQLAlchemy / Alembic |
| Banco | PostgreSQL |
| Mensageria IoT | MQTT + Mosquitto |
| ML | scikit-learn + PyTorch |
| Dados | Pandas + NumPy, DVC |
| Experimentos | MLflow |
| Testes | Pytest, HTTPX, K6 |
| Containers / CI/CD | Docker / GitHub Actions |
| Observabilidade | Prometheus + Grafana |

## Roadmap arquitetural

1. **Agora — monólito modular:** API, domínio, serviços, banco e primeiro modelo.
2. **Evolução de dados:** ingestão MQTT, processamento assíncrono e pipelines.
3. **MLOps:** registro de modelos, experimentos, deploy e monitoramento.
4. **Escalabilidade:** avaliar extração de serviços quando houver demanda operacional.

## Estado atual

| Camada | Implementado |
|---|---|
| Adapters | `adapters/api/routes/health.py`: `/health` (liveness) e `/health/ready` (readiness) |
| Infrastructure | `infrastructure/config.py`: configuração via `pydantic-settings` (`PMI_*`); `infrastructure/database/health.py`: verificação de conexão com PostgreSQL (psycopg 3) |
| Banco | PostgreSQL 17 no Compose, volume persistente, health check `pg_isready` |
| Domain | `domain/equipment/`: entidade `Equipment` (tag, tipo, criticidade, ciclo de vida de status), erros de domínio e port `EquipmentRepository` |
| Persistência | SQLAlchemy 2.1 (`infrastructure/database/models`), `SqlAlchemyEquipmentRepository` (`infrastructure/repositories`), migrações Alembic aplicadas pelo serviço `migrate` |
| Application | `application/equipment/service.py`: casos de uso de Equipment Management; `application/unit_of_work.py`: port de transação |
| API | `/api/v1/equipment` (cadastro, consulta, listagem, alteração, mudança de status); erros de domínio traduzidos em `404`/`409`/`422` |
| ML | ainda não iniciado |
| Qualidade | Ruff, MyPy strict, Pytest (cobertura ≥ 85%), teste de arquitetura, Bandit, pip-audit |
| Containers | `Dockerfile` multi-stage (uv, usuário não-root), `compose.yaml` com health check, smoke tests `-m container` e integração `-m integration` no CI, teste de persistência do volume |
