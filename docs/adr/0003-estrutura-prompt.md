# 0003. Manter prefixo estável no prompt para o cache do provider

- Status: aceita
- Data: 2026-12-22
- Nível: software

## Contexto

O provider simulado (formato OpenAI) tem prompt caching **por prefixo**: a partir de 1024 tokens
em comum com uma chamada dos últimos 5 minutos, o trecho repetido é cobrado a 10% do preço. Na
aplicação recebida, `system_prompt()` retornava `"Data e hora atual: {now}\n\n{MANUAL}"` — o
timestamp no **primeiro token** do system message. Como o timestamp muda a cada chamada, nenhuma
chamada compartilhava prefixo com a anterior: `cached_tokens` ficava em 0 e toda chamada pagava o
preço cheio. É a causa do INC-04 (fatura triplicada, sem erro, a partir de 12/08 — exatamente
quando a feature de data/hora entrou no `CHANGELOG.md`).

## Opções consideradas

1. Remover a data/hora do prompt.
2. Mover a data/hora para o fim do system message.
3. Mover a data/hora para o fim do user message.

## Decisão

Opção 2. `system_prompt()` passa a retornar `f"{MANUAL}\n\nData e hora atual: {now}"` — o
`MANUAL` (estável, ~1400 tokens) vira o prefixo comum entre chamadas consecutivas, e a data/hora
vai para o fim, preservando a feature de enviar data/hora em toda chamada (não-negociável).

Motivo: o cache de prefixo casa o começo; com o `MANUAL` no início, duas chamadas seguidas
compartilham ~1400 tokens de prefixo (>= 1024). A opção 1 quebra a feature; a opção 3 funciona mas
espalha a montagem do prompt em dois lugares, sem ganho.

## Consequências

- Melhora: chamadas seguidas ao modelo reaproveitam o prefixo (custo de entrada cai ~90% no trecho
  cacheado), revertendo o INC-04.
- Piora: nenhuma — a data/hora continua presente (o avaliador confere no trace em development).
- Necessário: se o `MANUAL` for encurtado abaixo de 1024 tokens, o ganho de cache some.

## Evidência

Suíte: `inc04-prefixo-cache-provider` (FAIL -> PASS) — a chamada `answer` mais recente em
`/admin/calls` tem `cached_tokens >= 1024` (medido: 1408).
