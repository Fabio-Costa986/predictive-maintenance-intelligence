# ADR-003 — PostgreSQL como banco principal

- **Status:** Aceita
- **Data:** 2026-12-17

## Contexto

A plataforma precisa persistir cadastro de equipamentos, telemetria, predições
e alertas, com integridade transacional, consultas analíticas sobre séries
temporais e suporte maduro em Python e Docker.

## Decisão

Usar **PostgreSQL** como banco principal, acessado com **SQLAlchemy** e com o
schema versionado por **Alembic**. O acesso ao banco fica em
`infrastructure/database` e `infrastructure/repositories`, implementando os
*ports* de repositório definidos no domínio.

## Consequências

- Transações ACID, constraints e tipos ricos (JSONB, timestamps com fuso).
- Testes de integração rodam contra um PostgreSQL real em container, não SQLite,
  para evitar diferenças de comportamento.
- Se o volume de telemetria exigir, extensões como TimescaleDB podem ser
  avaliadas em um novo ADR sem mudar o domínio.
