# 0005. Política de telemetria: captura por ambiente e redação de PII no Collector

- Status: aceita
- Data: 2026-12-22
- Nível: corporativa

## Contexto

Na aplicação recebida, `main.py` gravava `app.question`, `app.prompt` (com o `employee_block`,
que contém CPF e salário) e `app.answer` como atributos de span, e `telemetry.py` exportava OTLP
**direto para o Jaeger**. Numa auditoria (INC-06), o DPO encontrou CPF e salário de colaboradores
nos traces de produção — acessíveis a todo o time de engenharia e retidos por semanas. O suporte
precisa ver o que o assistente recebeu; o DPO precisa que dado pessoal não fique espalhado. As
duas coisas precisam ser verdade ao mesmo tempo.

## Opções consideradas

1. Redigir só na aplicação (não capturar conteúdo em produção).
2. Redigir só no Collector.
3. Captura por ambiente na aplicação + redação no Collector (última barreira).

## Decisão

Opção 3. Duas camadas com responsabilidades distintas:

- **Aplicação decide o que capturar**, por `APP_ENV` (uma configuração só): em `production` não
  captura conteúdo (pergunta, mensagens ao modelo, resposta); em `development` captura as
  mensagens ao modelo (`app.system_prompt` e `app.prompt`), para o suporte investigar.
- **Collector é a última barreira**: um `transform` OTTL (`replace_pattern`) redige CPF
  (`[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}`) e salário (`[0-9]\.[0-9]{3},[0-9]{2}`) antes de
  exportar ao Jaeger, em qualquer ambiente.

Motivo: redigir só na aplicação não protege contra o que alguém capturar por engano amanhã; o
Collector é o ponto único, reversível, onde se decide o que sai e para onde. A redação é parcial
(`replace_pattern`), então o suporte ainda vê a mensagem, só com o dado sensível mascarado.

## Consequências

- Melhora: CPF e salário nunca chegam ao Jaeger, em produção e em development; suporte investiga
  em development; o contrato de observabilidade (spans por etapa, convenções GenAI) é mantido.
- Piora: em development há uma cópia temporária do conteúdo no trace (sem PII após a redação).
- Necessário: manter os padrões de redação atualizados quando novos dados sensíveis entrarem no
  contexto.

## Evidência

- Suíte: `inc06-pii-telemetria` (FAIL -> PASS) — busca por CPF e salários em
  `curl .../api/traces?service=vereda-assistant&limit=500` retorna vazio.
- Manual (development): o trace mostra "Data e hora atual: …" e os marcadores `[CPF]`/`[VALOR]`
  no lugar do dado; em production não há conteúdo algum.
