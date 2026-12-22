# Spec: Observabilidade (INC-06, requisito 3)

## ADDED Requirements

### Requirement: Collector no caminho e spans por etapa
A aplicação exporta OTLP para o OpenTelemetry Collector, que é quem exporta para o Jaeger.

#### Scenario: serviço do collector no compose
- **GIVEN** o repositório na branch de desenvolvimento
- **WHEN** `docker compose config` é executado
- **THEN** o serviço `otel-collector` aparece, e a aplicação exporta para ele (não direto ao Jaeger)

#### Scenario: trace com span por etapa
- **WHEN** uma pergunta que chega ao modelo é feita e o trace é aberto no Jaeger
- **THEN** há um span por etapa (mínimo: consulta ao cache, busca de trechos e chamada ao modelo),
      o span raiz carrega a empresa (`app.tenant_id`) e a origem (`app.origin`), e o span da chamada
      ao modelo traz `gen_ai.request.model`, `gen_ai.usage.input_tokens`,
      `gen_ai.usage.output_tokens` e `gen_ai.usage.cache_read.input_tokens`

### Requirement: Captura de conteúdo por ambiente
A captura de conteúdo (pergunta, mensagens ao modelo, resposta) é decidida por uma única configuração.

#### Scenario: production sem conteúdo
- **GIVEN** a aplicação em `production`
- **WHEN** uma pergunta é feita e os traces são consultados no Jaeger
- **THEN** nenhum trace contém a pergunta, as mensagens enviadas ao modelo ou a resposta

#### Scenario: development com mensagens ao modelo
- **GIVEN** a aplicação em `development` (subida conforme o README)
- **WHEN** uma pergunta é feita
- **THEN** o trace mostra as mensagens enviadas ao modelo (system e user), incluindo data e hora atuais

### Requirement: Redação de PII no Collector
Em qualquer ambiente, CPF e salários nunca chegam ao Jaeger.

#### Scenario: busca por CPF e salários vazia
- **WHEN** `curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=500"` é consultado
- **THEN** a busca pelo padrão de CPF (`\d{3}\.\d{3}\.\d{3}-\d{2}`) e pelos salários do hr-fake
      não encontra nada (resultado 0)
