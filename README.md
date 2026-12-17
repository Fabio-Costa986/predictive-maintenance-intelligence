# Predictive Maintenance Intelligence

Plataforma industrial de manutenção preditiva: ingestão de dados de sensores,
modelos de Machine Learning para predição de falhas e estimativa de vida útil,
exposta via API e operada com práticas de MLOps.

> Princípio de desenvolvimento: nenhum componente entra no projeto sem uma
> estratégia de testes correspondente.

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
uv sync                      # cria .venv e instala dependências
cp .env.example .env         # opcional
uv run uvicorn predictive_maintenance.main:app --reload
```

Acesse `http://127.0.0.1:8000/health` e a documentação em `http://127.0.0.1:8000/docs`.

## Verificações de qualidade

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src/
uv run pytest --cov --cov-report=term-missing
uv run bandit -r src
uv run pip-audit --skip-editable
```

## Arquitetura

Monólito modular com Arquitetura Hexagonal (Ports and Adapters). As dependências
apontam para dentro: `adapters`/`infrastructure` → `application` → `domain`.
Um teste de arquitetura impede que o domínio dependa de frameworks.

```
src/predictive_maintenance/   código da aplicação
  adapters/api/routes/        entrada HTTP (FastAPI)
  infrastructure/             configuração e implementações técnicas
  main.py                     composition root
tests/                        testes organizados por tipo
  unit/ api/ architecture/ integration/ data_quality/ model/ performance/ security/ e2e/
docs/                         arquitetura e ADRs
artifacts/                    artefatos locais (não versionados)
.github/workflows/            pipelines de CI e segurança
```

As camadas `domain/`, `application/` e `ml/` são criadas junto com seus primeiros
componentes. Veja [docs/architecture.md](docs/architecture.md) e as decisões em
[docs/adr](docs/adr/README.md).
