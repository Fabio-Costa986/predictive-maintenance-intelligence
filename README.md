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

## Docker

```bash
docker compose up -d --build --wait   # constrói a imagem e espera o health check
uv run pytest -m container            # smoke tests contra o container
docker compose down
```

A imagem é multi-stage (dependências instaladas com `uv` no estágio de build),
roda como usuário sem privilégios, com sistema de arquivos somente leitura e
health check em `/health`. A porta pode ser alterada com `PMI_API_PORT`.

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
