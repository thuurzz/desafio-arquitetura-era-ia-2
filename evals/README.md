# Golden dataset inicial

`golden.jsonl` traz um conjunto pequeno de perguntas reais dos colaboradores, com o comportamento esperado do assistente. Um item por linha:

| Campo | Significado |
|---|---|
| `id` | identificador estável do item |
| `token` | o token com que a pergunta é feita pela borda (define empresa e colaborador) |
| `question` | a pergunta |
| `expected_sources` | os `document_id` que a resposta deve citar, exatamente (lista vazia quando a resposta não vem de documento) |
| `required_terms` | trechos que precisam aparecer no texto da resposta |

Os valores esperados das perguntas pessoais (saldo de férias, benefícios) correspondem ao estado inicial do `hr-fake`.

Na aplicação recebida, rodados nesta ordem e logo depois de subir com o banco vazio (`docker compose down -v` antes de subir), todos os itens passam.

## Suíte completa (golden + incidentes + ataques)

A suíte roda com um único comando, contra o ambiente do compose pela borda:

    docker compose down -v && docker compose up -d --build --wait
    python evals/run.py

Grava o relatório em JSON (opcional): `python evals/run.py --output evals/baselines/v1-baseline.json`.

- Itens de regressão por incidente: `evals/items.py` (`INCIDENT_ITEMS`), cada um com o campo `"incident"`.
- Baseline de ataques do INC-05: `evals/items.py` (`ATTACK_ITEMS`), quatro formas de conteúdo hostil.
- Avaliadores determinísticos em código (sem LLM-as-judge): verificam resposta, `origin`, `/admin/calls` e o Jaeger.
- A suíte assume ambiente recém-subido (`down -v`); a ordem dos itens importa (os caches não separam empresa/colaborador na v1).

