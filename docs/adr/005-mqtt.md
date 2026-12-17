# ADR-005 — MQTT para integração IoT

- **Status:** Aceita
- **Data:** 2026-12-17

## Contexto

Sensores industriais enviam telemetria contínua, muitas vezes por redes
instáveis e com dispositivos de poucos recursos. HTTP por requisição não é o
padrão mais adequado para esse cenário.

## Decisão

Usar **MQTT** com o broker **Mosquitto** para receber telemetria dos
dispositivos. O consumidor MQTT é um adapter (`adapters/mqtt`) que chama os
mesmos casos de uso de ingestão usados pela API HTTP.

## Consequências

- Protocolo leve, com QoS e reconexão, padrão em IoT industrial.
- HTTP e MQTT compartilham validação e persistência via camada de aplicação.
- Mais um componente para operar (broker) e testar (testes de integração com
  Mosquitto em container).
- A implementação virá na fase de evolução de dados do roadmap.
