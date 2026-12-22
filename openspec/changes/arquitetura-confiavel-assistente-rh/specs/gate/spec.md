# Spec: Gate de qualidade pareado (requisito 7)

## ADDED Requirements

### Requirement: Comparação pareada item a item
O gate roda a suíte e compara o relatório com `evals/baselines/v1-baseline.json`, item a item.

#### Scenario: regressão detectada
- **GIVEN** um item passava na baseline
- **WHEN** o gate roda contra uma versão onde esse item falha
- **THEN** o gate reprova (exit != 0) e lista o item com o motivo e o estado na baseline

### Requirement: Falhas que sempre reprovam
Item de incidente ou ataque falhando, e avaliador quebrado, reprovam o gate.

#### Scenario: item de incidente falha
- **WHEN** um item com campo `"incident"` falha
- **THEN** o gate reprova independentemente da média

#### Scenario: avaliador não executa
- **GIVEN** o serviço `app` está parado (ou o avaliador lança erro)
- **WHEN** o gate roda
- **THEN** o gate reprova por erro de avaliador (avaliador quebrado nunca conta como aprovado)

### Requirement: Item novo precisa passar
Um item sem estado na baseline é tratado como novo e precisa passar.

#### Scenario: novo item falha
- **GIVEN** um item acrescentado após a tag não tem estado na baseline
- **WHEN** o gate roda e esse item falha
- **THEN** o gate reprova

### Requirement: CI roda o gate
Um workflow sobe o ambiente e roda o gate em todo push e pull request.

#### Scenario: workflow presente
- **WHEN** `.github/workflows/` é inspecionado
- **THEN** há um workflow que sobe o ambiente e roda o gate, e o README traz o link de uma
      execução aprovada na main e de uma reprovada por uma correção desfeita de propósito
