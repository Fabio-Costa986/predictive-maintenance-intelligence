# ADR-002 — Arquitetura Hexagonal (Ports and Adapters)

- **Status:** Aceita
- **Data:** 2026-12-17

## Contexto

O sistema integra FastAPI, MQTT, PostgreSQL, MLflow e bibliotecas de ML que
devem poder ser substituídas ou testadas isoladamente. As regras de negócio
(equipamentos, telemetria, predições, manutenção) não podem ficar acopladas a
esses frameworks.

## Decisão

Adotar **Arquitetura Hexagonal** com princípios de Clean Architecture e SOLID,
em quatro camadas dentro de `src/predictive_maintenance/`:

| Camada | Pacote | Conteúdo |
|---|---|---|
| Domain | `domain/` | Entidades, objetos de valor, regras de negócio e *ports* (interfaces) |
| Application | `application/` | Casos de uso e orquestração |
| Infrastructure | `infrastructure/` | Implementações técnicas: banco, mensageria, MLflow, storage, configuração |
| Adapters | `adapters/` | Entradas: API HTTP, MQTT, datasets |

O código de ML fica em `ml/` (pré-processamento, features, treino, avaliação,
inferência) e é usado pela aplicação por meio de *ports*.

`main.py` é o *composition root*: é o único ponto que conhece todas as camadas e
as conecta.

**Regra de dependência:** as dependências apontam para dentro.

- `domain` não importa frameworks (FastAPI, SQLAlchemy, Pydantic Settings,
  scikit-learn, PyTorch, Pandas, NumPy, MLflow, MQTT) nem outras camadas.
- `application` não importa `infrastructure`, `adapters` nem frameworks
  técnicos (web, banco, mensageria, MLflow).

## Consequências

- O domínio é testável com testes unitários puros, sem banco nem servidor.
- PostgreSQL, modelos ou fontes de dados podem ser trocados implementando
  outro adapter, sem reescrever o domínio.
- Mais código de mapeamento entre camadas (entidades ↔ modelos ORM ↔ schemas).
- A regra de dependência é verificada automaticamente em
  `tests/architecture/test_layer_dependencies.py`.
- As pastas de cada camada são criadas quando o primeiro componente real chega,
  nunca antecipadamente.
