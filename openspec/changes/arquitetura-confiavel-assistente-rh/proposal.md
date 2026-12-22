# Proposta: Arquitetura confiável para o assistente de RH

## O quê e por quê

O assistente "Vereda RH" está em produção com seis incidentes abertos — nenhum derrubou o
sistema (todos responderam 200), mas todos entregaram uma resposta plausível e errada. A falha
não é exceção: é arquitetura em volta das chamadas de IA (o que entra na chave do cache, o que
pode ser cacheado, como o índice acompanha os documentos, como o prompt é montado, o que entra
na telemetria e o que chega ao contexto do modelo).

Este change transforma cada incidente em um fato observável, num item de teste que reprova a
aplicação recebida, numa correção arquitetural e numa prova automatizada (gate pareado local + CI)
de que nenhum deles volta.

## Escopo

1. **Diagnóstico** — reproduzir e registrar os seis incidentes em `docs/incidents/INC-0N.md`
   (comando de reprodução, evidência, causa no código, ADR e ids dos itens que cobrem).
2. **Suíte + baseline** — itens de regressão por incidente + baseline de ataques do INC-05,
   rodando pela borda com avaliadores determinísticos; relatório versionado e tag `v1-baseline`
   (com `app/` idêntico ao repo base).
3. **Observabilidade** — OpenTelemetry Collector no meio, spans por etapa, convenções GenAI,
   política de captura por ambiente e redação de PII (CPF/salário) no Collector.
4. **Cache que não mente** — chave por tenant; respostas pessoais nunca reaproveitadas; prefixo
   do provider cacheado (INC-01/02/04).
5. **Índice acompanha os documentos** — reindex idempotente que trata remoção; invalidação de
   respostas derivadas quando a base muda (INC-03).
6. **Conteúdo hostil não vira instrução** — defesa fora do modelo cobrindo as quatro formas;
   `docs/threat-model.md` (INC-05).
7. **Gate** — comparação pareada com a baseline, local e no GitHub Actions.
8. **Decisões registradas** — ADRs (um por decisão) + threat model.

## Fora de escopo (não avaliado, não construir)

- Autenticação real e AI Gateway (a borda simula identidade; `llm.py` fala com o provider direto).
- LLM-as-a-judge, Ragas, avaliação por juízo semântico (o modelo é simulado; avaliadores são código).
- Retrieval híbrido, reranking, query planning. A busca vetorial recebida é suficiente.
- Calibração do threshold do cache semântico (0,92 pode ficar).
- Tail sampling, métricas OTel, dashboards, alertas.
- Qualidade do texto gerado e escrita de prompts.
- Concorrência (duas requisições iguais chamando o modelo duas vezes não é defeito aqui).
- Fluxo de aprovação humana de documentos (se a defesa do INC-05 precisar de estado intermediário,
  não pode exigir passo manual para documentos legítimos).
- Migração de conteúdo antigo dos caches (o avaliador sobe com `down -v`).
- Defeitos da aplicação recebida fora dos incidentes (detecção de pergunta pessoal por keywords,
  gravação de "não encontrei" no cache) — se mexer, os itens do golden continuam passando.

## Non-goals explícitos

- Não reescrever a aplicação nem trocar de linguagem.
- Não desligar nenhum cache (isso resolveria INC-01/02 e devolveria o custo do INC-04).
- Não alterar `provider-fake/`, `hr-fake/`, `edge/`, `incidents/` e `app/knowledge_base/`.
- Não mudar o contrato do assistente (rotas, campos, valores de `origin`).
