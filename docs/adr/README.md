# Architecture Decision Records

Registro das decisões arquiteturais do Predictive Maintenance Intelligence.
Cada ADR descreve o contexto, a decisão e as consequências. As decisões são
revisadas conforme o projeto evolui: uma decisão substituída não é apagada,
recebe o status **Substituída** e aponta para a nova.

| ADR | Decisão | Status |
|---|---|---|
| [ADR-001](001-modular-monolith.md) | Monólito modular | Aceita |
| [ADR-002](002-hexagonal-architecture.md) | Arquitetura Hexagonal | Aceita |
| [ADR-003](003-postgresql.md) | PostgreSQL como banco principal | Aceita |
| [ADR-004](004-fastapi.md) | FastAPI como API de ingestão | Aceita |
| [ADR-005](005-mqtt.md) | MQTT para integração IoT | Aceita |
| [ADR-006](006-mlflow.md) | MLflow para gerenciamento de modelos | Aceita |
| [ADR-007](007-quality-gates.md) | Pytest e Quality Gates para qualidade | Aceita |

Para uma nova decisão, copie o formato de um ADR existente, use o próximo número
e adicione-o a esta tabela.
