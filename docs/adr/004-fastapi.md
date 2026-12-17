# ADR-004 — FastAPI como API de ingestão

- **Status:** Aceita
- **Data:** 2026-12-17

## Contexto

A plataforma expõe endpoints para cadastro de equipamentos, ingestão de
telemetria, consultas de histórico, predição de falhas e RUL. É preciso validar
os dados na entrada, documentar o contrato e ter bom desempenho.

## Decisão

Usar **FastAPI** com **Pydantic** como adapter HTTP, em `adapters/api`. As rotas
apenas convertem requisições em chamadas de casos de uso e convertem os
resultados em respostas; não contêm regra de negócio.

## Consequências

- Validação de entrada e documentação OpenAPI automáticas.
- Schemas Pydantic da API ficam no adapter e são distintos das entidades de domínio.
- A API é testada com o `TestClient`/HTTPX em `tests/api`, e os contratos em `tests/contract`.
