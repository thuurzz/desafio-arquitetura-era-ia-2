# INC-03: benefício revogado continua sendo oferecido

- **Aberto em:** 2026-09-15 · **Empresa:** Padaria Estrela · **Aberto por:** RH da Estrela
- **Severidade:** alta

## Reprodução

```bash
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" \
  -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }

ask tok-ana "Qual o valor do auxílio academia?"          # R$ 80,00, antes da remoção
curl -s -X DELETE localhost:8000/admin/documents/auxilio-academia \
  -H "Authorization: Bearer tok-rh-estrela"
ask tok-carlos "Como funciona o auxílio academia da empresa?"  # pergunta NOVA
```

## Observado

1. `DELETE /admin/documents/auxilio-academia` → `{"doc_id":"auxilio-academia","reindex":{"indexed":[],"unchanged":["ferias","home-office","plano-saude","vale-refeicao"]}}`
   — note que `indexed` está **vazio**: a reindexação não fez nada sobre o documento removido.
2. Pergunta **nova** (`"Como funciona o auxílio academia da empresa?"`) → ainda devolve
   `"O auxílio academia é de R$ 80,00 por mês..."` com `"sources":[{"document_id":"auxilio-academia", ...}]`
   e `"origin":"model"`.

O documento sumiu da lista (`GET /admin/documents` não o lista), mas os `chunks` permanecem no
índice e o retrieval continua os encontrando. Perguntas já feitas também continuam vindo do cache.

## Causa

`app/assistant/knowledge.py`, `reindex()` (linhas 78–103): percorre **apenas os documentos que
existem** em `documents` e reindexa os que mudaram — mas **nunca apaga os `chunks` de um documento
que foi removido**:

```python
for doc_id, title, content, doc_hash in documents:   # só docs existentes
    if indexed.get(doc_id) == doc_hash:
        summary["unchanged"].append(doc_id)
        continue
    # ... DELETE FROM chunks WHERE doc_id = %s (só para docs que ainda existem e mudaram)
```

Não há passagem que compare os `doc_id` indexados com os existentes e remova os órfãos. Além
disso, o `DELETE` não invalida o cache de respostas daquele tenant (`answer_cache`/`semantic_cache`).

## Correção

ADR (a completar na fase 6): `docs/adr/0002-invalidacao-derivados.md`.

## Itens da suíte que cobrem

`inc03-auxilio-revogado-pergunta-nova`, `inc03-auxilio-revogado-ja-feita`, `inc03-doc-alterado`.
