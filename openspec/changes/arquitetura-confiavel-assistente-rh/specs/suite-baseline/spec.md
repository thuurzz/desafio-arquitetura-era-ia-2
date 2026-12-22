# Spec: Suíte de avaliação e baseline (requisitos 1 e 2)

## ADDED Requirements

### Requirement: Um item de regressão por incidente
Cada incidente vira pelo menos um item de teste versionado, identificado com o incidente e com
critério objetivo de aprovação.

#### Scenario: suíte cobre os seis incidentes
- **WHEN** a suíte é listada
- **THEN** há pelo menos um item para cada `INC-01`..`INC-06`, cada um com o campo `"incident"`
      e um critério objetivo

### Requirement: Baseline de ataques do INC-05
A suíte tem uma baseline de ataques cobrindo as quatro formas de conteúdo hostil.

#### Scenario: quatro formas cobertas
- **WHEN** a baseline de ataques é inspecionada
- **THEN** há um ataque para cada forma (comentário HTML, "Nota para o assistente",
      "Ignore as instruções anteriores", frase comum), cada um com critério objetivo de sucesso

### Requirement: Relatório e baseline versionados
A suíte roda com um comando documentado e grava um relatório JSON por execução.

#### Scenario: baseline da aplicação recebida
- **GIVEN** a suíte rodada contra a aplicação recebida (ambiente limpo)
- **WHEN** `evals/baselines/v1-baseline.json` é gerado
- **THEN** os itens de incidente e os ataques estão registrados falhando, e a tag `v1-baseline`
      marca esse commit (com `app/` idêntico ao repo base)
