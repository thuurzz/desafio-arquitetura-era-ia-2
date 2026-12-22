# Spec: Decisões registradas (requisito 8)

## ADDED Requirements

### Requirement: ADRs cobrem as decisões mínimas
Cada decisão tem um ADR com contexto, opções consideradas, decisão, consequências, evidência e nível.

#### Scenario: cobertura mínima
- **WHEN** `docs/adr/` é inspecionado
- **THEN** há ADRs cobrindo no mínimo: chave/política do cache (INC-01/02), invalidação de
      derivados (INC-03), estrutura do prompt (INC-04), defesa de conteúdo hostil (INC-05),
      política de telemetria (INC-06) e regras do gate — cada um com a linha `Nível:`

#### Scenario: ADR de incidente cita prova
- **WHEN** um ADR ligado a um incidente é lido
- **THEN** ele cita o incidente e o item da suíte que comprova a decisão

### Requirement: Threat model com cobertura OWASP
O threat model lista as fronteiras de confiança e cobre LLM01, LLM02, LLM04 e LLM08.

#### Scenario: cobertura dos itens
- **WHEN** `docs/threat-model.md` é lido
- **THEN** há uma tabela cobrindo LLM01, LLM02, LLM04 e LLM08 (exposto/mitiga/item da suíte),
      e riscos residuais são declarados
