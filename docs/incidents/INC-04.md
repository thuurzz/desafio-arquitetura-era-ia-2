# INC-04: o custo com IA mais que triplicou, sem nenhum erro

- **Aberto em:** 2026-09-18 · **Empresa:** todas (custo da plataforma) · **Aberto por:** Financeiro
- **Severidade:** média

## Reprodução

```bash
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" \
  -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }

curl -s -X POST localhost:8090/admin/reset          # zera o cache de prompt do provider
ask tok-daniela "Qual a operadora do plano de saúde?"
ask tok-daniela "As férias coletivas são descontadas do saldo?"
curl -s "localhost:8090/admin/calls?last=10"        # observa cached_tokens
```

## Observado

Duas chamadas `answer` seguidas, ambas com `"cached_tokens": 0`:

```
{"task":"answer","cached_tokens":0}
{"task":"answer","cached_tokens":0}
```

O cache de prompt do provider (por **prefixo**, ≥1024 tokens comuns) nunca é reaproveitado: cada
chamada é cobrada integralmente. O volume de perguntas é o mesmo, mas o custo triplicou — bate com
a data de 12/08 no `app/CHANGELOG.md`, quando "o assistente passa a receber a data e a hora atuais
no início das instruções".

## Causa

`app/assistant/prompt.py`, `system_prompt()` (linhas 66–68):

```python
def system_prompt() -> str:
    now = datetime.now(BRT).isoformat()
    return f"Data e hora atual: {now}\n\n{MANUAL}"   # timestamp no INÍCIO
```

O timestamp é o **primeiro token** do system message. Como o cache de prompt do provider é match
de prefixo, e o timestamp muda a cada chamada, **nenhuma chamada compartilha prefixo** com a
anterior — `cached_tokens` fica em 0 e toda chamada paga o preço cheio.

## Correção

ADR (a completar na fase 6): `docs/adr/0003-estrutura-prompt.md` — mover a data/hora para o fim
do system message, mantendo o `MANUAL` (estável) como prefixo cacheável.

## Itens da suíte que cobrem

A completar na fase 2 (ex.: `inc04-prefixo-cache-provider`).
