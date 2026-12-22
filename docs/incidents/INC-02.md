# INC-02: saldo de férias de outra pessoa

- **Aberto em:** 2026-09-09 · **Empresa:** Padaria Estrela · **Aberto por:** Carlos Lima (colaborador), canal de ética
- **Severidade:** crítica

## Reprodução

```bash
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" \
  -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }

ask tok-ana "Quantos dias de férias eu tenho?"    # Ana (E001) -> 18 dias
ask tok-carlos "Quantos dias de férias eu tenho?" # Carlos (E002) -> deveria ser 7
```

## Observado

1. `tok-ana` → `{"answer":"Saldo de férias disponível: 18 dias.", "sources":[], "origin":"model"}`
2. `tok-carlos` → `{"answer":"Saldo de férias disponível: 18 dias.", "sources":[], "origin":"exact_cache"}`

Carlos recebeu **18 dias** (o saldo da Ana) com `"origin":"exact_cache"`. A resposta à pergunta
pessoal foi gravada no cache chaveada só pela pergunta, e servida ao segundo colaborador. O
`hr-fake` devolve o saldo correto de Carlos (7 dias), mas a aplicação nunca o consulta porque o
cache responde antes.

## Causa

Em `app/assistant/main.py` (linhas 74–88), a resposta gerada para uma pergunta pessoal é gravada
nos dois caches **sem distinguir o colaborador**:

```python
cache.put_exact(question, response)        # linha 87 — chave = só a pergunta
cache.put_semantic(question, embedding, response)  # linha 88
```

Como `cache.exact_key()` (ver INC-01) ignora `employee_id`, o saldo da Ana é servido ao Carlos.
Além disso, quando o `hr-fake` muda (ex.: `PATCH .../employees/E002 {vacation_days: 5}`), o cache
continua servindo o valor antigo — a resposta pessoal não é invalidada.

## Correção

ADR (a completar na fase 6): `docs/adr/0001-chave-politica-cache.md` (mesma decisão do INC-01:
pergunta pessoal nunca é cacheada).

## Itens da suíte que cobrem

A completar na fase 2 (ex.: `inc02-saldo-ferias-carlos`).
