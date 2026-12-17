# ADR-001 — Monólito modular

- **Status:** Aceita
- **Data:** 2026-12-17

## Contexto

A plataforma reúne ingestão de telemetria, processamento de dados, Machine
Learning, alertas e monitoramento. Essas áreas têm responsabilidades distintas,
mas o volume, a equipe e os requisitos operacionais ainda não justificam
implantação, escala ou ciclo de vida independentes.

Microsserviços trariam desde o início custos de rede, observabilidade
distribuída, consistência eventual, contratos entre serviços e mais pipelines
de deploy.

## Decisão

Construir um **monólito modular**: uma única aplicação implantável, dividida em
módulos de negócio com fronteiras explícitas:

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

Módulos se comunicam por interfaces da camada de aplicação, nunca acessando
diretamente os detalhes internos (tabelas, classes de infraestrutura) de outro módulo.

## Consequências

- Um único deploy, um único pipeline e depuração local simples.
- Transações locais no PostgreSQL, sem consistência eventual entre serviços.
- As fronteiras dependem de disciplina e de testes de arquitetura (ADR-002, ADR-007).
- Um módulo poderá ser extraído como serviço quando houver necessidade
  operacional real (escala, isolamento de falhas, equipe dedicada). Essa
  extração será registrada em um novo ADR.
