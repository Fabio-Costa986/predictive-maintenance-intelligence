# Arquitetura lógica

Arquitetura modular, organizada por responsabilidades. A qualidade é transversal:
cada camada tem seus próprios testes.

| Camada | Responsabilidades | Pacote / ferramenta | Testes |
|---|---|---|---|
| Data Engineering | Ingestão, validação, transformação | `predictive_maintenance.data` | `tests/data_quality`, `tests/integration` |
| Machine Learning | Features, treino, avaliação, inferência | `predictive_maintenance.features`, `predictive_maintenance.models` | `tests/model`, `tests/unit` |
| Application Layer | FastAPI, serviços, PostgreSQL | `predictive_maintenance.api`, `predictive_maintenance.services` | `tests/api`, `tests/integration`, `tests/e2e` |
| Quality Engineering | Unit, Integration, API, Data, ML, E2E, Security, Performance | Pytest, Playwright, Coverage.py, Allure | todos |
| MLOps & CI/CD | GitHub Actions, Docker, MLflow, deployment | `.github/workflows` | pipelines |
| Observabilidade | Grafana, Prometheus, Evidently AI | — | `tests/performance` |

## Estado atual (Implementação 01)

- Fundação do repositório, gestão de dependências com `uv`.
- API mínima com endpoint `/health`.
- Configuração via `pydantic-settings` (variáveis `PMI_*`).
- CI: Ruff, formatação, MyPy (strict), Pytest com cobertura mínima de 85%.
- Segurança: Bandit e pip-audit em workflow próprio.
