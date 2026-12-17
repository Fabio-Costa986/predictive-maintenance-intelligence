# ADR-006 — MLflow para gerenciamento de modelos

- **Status:** Aceita
- **Data:** 2026-12-17

## Contexto

Os modelos de risco de falha e RUL serão treinados e retreinados várias vezes.
É preciso rastrear parâmetros, métricas, datasets e artefatos, e promover
versões de modelo para produção de forma controlada.

## Decisão

Usar **MLflow** para rastreamento de experimentos e registro de modelos. A
integração fica em `infrastructure/mlflow` e é exposta à aplicação por *ports*
(por exemplo, um registro de modelos), para que domínio e casos de uso não
dependam do MLflow. Dados versionados com **DVC**.

## Consequências

- Reprodutibilidade de experimentos e histórico de versões de modelo.
- A inferência carrega o modelo promovido via *port*, permitindo trocar o
  backend de armazenamento.
- Mais um serviço para operar (servidor MLflow) nas fases de MLOps.
