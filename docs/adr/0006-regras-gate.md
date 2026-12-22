# 0006. Regras do gate de qualidade: comparação pareada com a baseline

- Status: aceita
- Data: 2026-12-22
- Nível: solução

## Contexto

Um gate que "reprova quando a média cai abaixo de 0,80" não diz o que piorou nem impede que um
item crítico quebre enquanto a média sobe. O desafio exige um gate que compare **cada item** desta
versão com o mesmo item na baseline (`v1-baseline.json`), falhe visivelmente quando o próprio
avaliador quebra e rode onde a decisão é tomada (localmente e no GitHub Actions).

## Opções consideradas

1. Threshold de média sobre a suíte.
2. Comparação pareada com a baseline, com regras de reprovação explícitas.

## Decisão

Opção 2. O gate (`evals/gate.py`) roda a suíte e compara item a item com
`evals/baselines/v1-baseline.json`. Reprova (exit != 0) quando:

- um item que **passava** na baseline falha agora (regressão);
- um item de incidente ou ataque falha agora;
- um avaliador não consegue executar (erro / serviço fora do ar) — avaliador quebrado nunca conta
  como aprovado;
- um item **novo** (sem estado na baseline) falha.

A baseline não é regenerada na `main`; itens novos são exigidos a passar. A saída lista cada item
reprovado com o motivo e o estado na baseline. Um workflow em `.github/workflows/` sobe o ambiente
e roda o gate em todo push e pull request.

Motivo: a comparação pareada transforma "melhorou em média" em "nenhum item piorou e nenhum item
de incidente regrediu", que é o que o time de fato precisa proteger.

## Consequências

- Melhora: regressão e item crítico quebram o gate visivelmente; erro de avaliador não passa
  despercebido; a decisão roda no PR (CI) e localmente.
- Piora: a suíte tem de ser determinística e o ambiente recém-subido (a baseline foi gerada com
  `down -v`).
- Necessário: qualquer item novo exige estado explícito (passa na baseline futura).

## Evidência

- `python3 evals/gate.py` na main -> "gate: APROVADO", exit 0.
- contra `app/` da v1-baseline -> "gate: REPROVADO" (11 itens de incidente/ataque), exit 1.
- com o serviço `app` parado -> "gate: REPROVADO" por avaliador quebrado, exit 1.
