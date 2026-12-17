# ADR-007 — Pytest e Quality Gates para qualidade

- **Status:** Aceita
- **Data:** 2026-12-17

## Contexto

Princípio do projeto: nenhum componente entra sem uma estratégia de testes
correspondente. A plataforma combina código de aplicação, dados e modelos de
ML, cada um com riscos de qualidade próprios.

## Decisão

Usar **Pytest** como base de testes, organizados por tipo em `tests/`
(`unit`, `integration`, `contract`, `api`, `architecture`, `model`,
`data_quality`, `performance`, `e2e`), e bloquear a integração de código por
**quality gates** no GitHub Actions:

| Gate | Ferramenta | Critério |
|---|---|---|
| Lint | Ruff | Sem erros |
| Formatação | Ruff format | Sem diferenças |
| Tipagem | MyPy (strict) | Sem erros |
| Testes | Pytest | Todos passam |
| Cobertura | Coverage.py | ≥ 85% (branch) |
| Arquitetura | Pytest (`tests/architecture`) | Regra de dependência respeitada |
| Segurança | Bandit, pip-audit | Sem achados |

Testes de performance usarão K6.

## Consequências

- Regressões e violações de arquitetura são barradas antes do merge.
- O tempo de pipeline cresce com novas suítes; testes lentos (integração, E2E,
  performance) poderão rodar em jobs separados.
- Novos tipos de verificação (qualidade de dados, desempenho de modelo) entram
  como novos gates à medida que os componentes correspondentes são criados.
