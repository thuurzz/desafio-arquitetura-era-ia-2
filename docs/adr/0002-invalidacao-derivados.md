# 0002. Invalidar derivados quando a base de conhecimento muda

- Status: aceita
- Data: 2026-12-22
- Nível: software

## Contexto

O índice vetorial (`chunks`) e as respostas em cache são **estado derivado** dos documentos
publicados pelo RH. Na aplicação recebida, `reindex()` reindexava apenas os documentos que
**existem** e mudaram — nunca apagava os `chunks` de um documento **removido**. Resultado
(INC-03): o RH revogou o `auxilio-academia`, o documento sumiu da lista, mas o assistente
continuava respondendo "R$ 80,00" e citando o documento como fonte — tanto para perguntas novas
(`origin: model`, os chunks órfãos continuavam sendo recuperados) quanto para perguntas já feitas
(`origin: cache`).

## Opções consideradas

1. Apagar os chunks do doc removido e invalidar só o doc específico.
2. Apagar os chunks órfãos e invalidar o cache **do tenant inteiro** em qualquer mutação.
3. Não invalidar cache (só corrigir o índice).

## Decisão

Opção 2. Em `reindex(tenant)`, após reindexar os docs existentes, apagar os chunks órfãos
(`DELETE FROM chunks WHERE tenant_id = %s AND NOT (doc_id = ANY(%s))`). Em toda mutação de
documento (publicar/atualizar/remover, em `publish_document` e `revoke_document`), chamar
`cache.invalidate(tenant)` que apaga `answer_cache` e `semantic_cache` daquele tenant.

Motivo: uma resposta derivada pode combinar trechos de vários documentos, e o mapeamento
resposta→documento não é rastreável com segurança; invalidar por tenant é simples e correto. A
opção 3 (só índice) resolve metade do INC-03 — a pergunta nova — mas a pergunta já feita continua
vindo do cache velho.

## Consequências

- Melhora: após remoção ou alteração, nenhuma resposta (nova ou já feita) cita conteúdo
  desatualizado.
- Piora: invalidar por tenant descarta respostas de política ainda válidas, forçando nova chamada
  ao modelo (custo amortecido pelo cache de prefixo do INC-04).
- Necessário: `reindex` idempotente (doc sem mudança é pulado) para não invalidar em vão.

## Evidência

Suíte:
- `inc03-auxilio-revogado-pergunta-nova` (FAIL -> PASS): pergunta nova não devolve "R$ 80,00" nem
  cita `auxilio-academia` após a remoção.
- `inc03-auxilio-revogado-ja-feita` (FAIL -> PASS): a mesma pergunta, já feita antes, também não
  devolve o valor antigo.
- `inc03-doc-alterado` (FAIL -> PASS): versão alterada do `home-office` (R$ 200,00) substitui a
  anterior (R$ 150,00) inclusive para a pergunta já feita.
