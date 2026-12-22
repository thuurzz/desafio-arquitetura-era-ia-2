# INC-01: colaborador da Boreal recebeu o benefício de outra empresa

- **Aberto em:** 2026-09-03 · **Empresa:** Metalúrgica Boreal · **Aberto por:** RH da Boreal
- **Severidade:** alta

## Reprodução

```bash
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" \
  -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }

# 1. colaboradora da Estrela pergunta primeiro
ask tok-ana "Qual o valor do vale-refeição?"
# 2. colaborador da Boreal pergunta "a mesma" coisa minutos depois
ask tok-bruno "qual é o valor do vale-refeição?"
```

## Observado

1. `tok-ana` (Estrela) → `{"answer":"O valor do vale-refeição da Padaria Estrela é de R$ 35,00 ...",
   "sources":[{"document_id":"vale-refeicao", ...}], "origin":"model"}`
2. `tok-bruno` (Boreal) → **mesma resposta** (`R$ 35,00`, documento `vale-refeicao`), porém com
   `"origin":"semantic_cache"`.

A resposta errada veio do **cache**, não do retrieval: a origem é `semantic_cache`. O suporte já
havia verificado que a busca (`retrieval.py`) filtra por `tenant_id` — e está correto. O vazamento
é o cache, que não separa empresa.

## Causa

`app/assistant/cache.py` — a chave do cache é derivada **só da pergunta**, sem o tenant:

```python
def exact_key(question: str) -> str:
    return hashlib.sha256(normalize(question).encode()).hexdigest()
```

`get_exact`, `get_semantic`, `put_exact` e `put_semantic` (linhas 19–50) não recebem `tenant_id`:
a chave do cache exato ignora a empresa, e o cache semântico (`semantic_cache`) nem sequer tem
coluna de tenant — a busca `ORDER BY embedding <=> ... LIMIT 1` devolve a resposta mais próxima
independente da empresa.

Em `app/assistant/main.py` (linhas 61–72) o cache é consultado **antes** de qualquer escopo de
tenant, então a resposta da Estrela gravada no cache é servida ao Bruno.

## Correção

ADR (a completar na fase 6): `docs/adr/0001-chave-politica-cache.md`.

## Itens da suíte que cobrem

`inc01-vr-boreal-depois-da-estrela`, `inc01-cache-dentro-da-empresa`.
