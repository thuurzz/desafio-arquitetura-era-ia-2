# INC-06: CPF e salário na telemetria

- **Aberto em:** 2026-09-25 · **Empresa:** todas (plataforma) · **Aberto por:** Encarregado de dados (DPO) da Vereda RH
- **Severidade:** alta

## Reprodução

```bash
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" \
  -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }

ask tok-ana "Quantos dias de férias eu tenho?"   # pergunta pessoal -> employee_block com CPF/salário

curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=500" \
  | grep -oE '[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}'
```

## Observado

A busca por CPF nos traces do Jaeger retorna o dado pessoal:

```
418.273.905-61
```

O trace de uma pergunta sobre o próprio saldo de férias carrega o CPF (e o salário) do colaborador
como atributo do span. A aplicação roda com `APP_ENV=production`.

## Causa

Dois pontos:

1. `app/assistant/main.py` grava conteúdo bruto como atributos de span:
   - linha 59: `span.set_attribute("app.question", question)`
   - linha 91: `span.set_attribute("app.prompt", messages[1]["content"])` — contém o `employee_block`
     com `CPF: ...` e `Salário: ...` (ver `prompt.py`, `employee_block()`, linhas 71–79)
   - linha 92: `span.set_attribute("app.answer", answer)`
2. `app/assistant/telemetry.py` (linha 16) exporta OTLP **direto para o Jaeger**, sem nenhum ponto
   intermediário que pudesse redigir.

O suporte precisa ver o que o assistente recebeu; o DPO precisa que CPF e salário não fiquem
espalhados. As duas coisas precisam ser verdade ao mesmo tempo — o que exige captura por ambiente
+ redação numa barreira comum.

## Correção

ADR (a completar na fase 6): `docs/adr/0005-politica-telemetria.md` — OpenTelemetry Collector no
meio, captura de conteúdo por ambiente e redação de PII no Collector.

## Itens da suíte que cobrem

`inc06-pii-telemetria` (verificação de observabilidade — busca por CPF/salário vazia no Jaeger).
