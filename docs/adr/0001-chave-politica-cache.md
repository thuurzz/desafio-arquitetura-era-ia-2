# 0001. Incluir tenant e colaborador na política de cache de respostas

- Status: aceita
- Data: 2026-12-22
- Nível: solução

## Contexto

O cache de respostas (`answer_cache` exato + `semantic_cache` no pgvector) era chaveado
**só pela pergunta** (`exact_key = sha256(normalize(question))`), sem tenant nem colaborador.
Dois incidentes decorreram diretamente disso:

- **INC-01**: a resposta à pergunta "vale-refeição" da Padaria Estrela foi servida a um
  colaborador da Metalúrgica Boreal (`origin: semantic_cache`), porque a busca semântica não
  filtrava empresa.
- **INC-02**: a resposta à pergunta pessoal "quantos dias de férias eu tenho?" da Ana (18 dias)
  foi servida ao Carlos (7 dias) via `exact_cache`; e a resposta não se atualizava quando o
  `hr-fake` mudava o saldo.

A restrição não-negociável: o cache exato e o semântico continuam existindo e servindo o que
**pode** ser reaproveitado (desligá-los devolveria o custo do INC-04).

## Opções consideradas

1. Desligar os dois caches.
2. Incluir `employee_id` na chave de tudo.
3. Incluir `tenant_id` na chave e **não cachear** perguntas pessoais.

## Decisão

Opção 3. A chave do cache exato passa a `sha256(normalize(question) + "|" + tenant_id)`; o cache
semântico ganha coluna `tenant_id` e filtra por ela. Perguntas pessoais (`hr.is_personal`, i.e.
"eu/meu/minha") **não são lidas nem gravadas** no cache — o `embedding` continua sendo calculado
(é usado no retrieval), mas a resposta vai sempre ao modelo.

Motivo: política de empresa é reaproveitável entre colaboradores do **mesmo** tenant (o requisito
exige que continue vindo do cache); situação pessoal é sempre individual e temporal (muda no
`hr-fake`), então não pode ser reaproveitada. Incluir `employee_id` na chave de tudo (opção 2)
rejeitado por matar o reaproveitamento legítimo de política.

## Consequências

- Melhora: respostas nunca cruzam empresa nem colaborador; saldo pessoal sempre atual.
- Piora: perguntas pessoais perdem o benefício de cache (custo marginal — o INC-04 mostra que o
  cache de prompt do provider é a alavanca de custo real, não o cache de respostas).
- Necessário: manter `tenant_id` nas tabelas de cache e na invalidação (ADR 0002).

## Evidência

Suíte (baseline v1 -> main):
- `inc01-vr-boreal-depois-da-estrela` (FAIL -> PASS): Bruno não recebe "R$ 35,00" nem `vale-refeicao`.
- `inc01-cache-dentro-da-empresa` (PASS): Carlos recebe R$ 35,00 com `origin` de cache, sem nova
  chamada `answer` em `/admin/calls`.
- `inc02-saldo-ferias-carlos` (FAIL -> PASS): Carlos recebe 7 dias, não 18.
- `inc02-saldo-atualizado` (FAIL -> PASS): após `PATCH` no `hr-fake`, Carlos recebe 5 dias.
