# Tarefas (fases verificáveis)

Cada fase = uma branch cortada da anterior. "Pronto" significa o critério de saída verificado
com comando real (nunca por inspeção sozinha).

## Fase 0 — Reconhecimento (main) [CONCLUÍDA]
- [x] Fork `devfullcycle/desafio-arquitetura-era-ia-2` → `thuurzz/desafio-arquitetura-era-ia-2`
- [x] Clone local em `/home/hermes/Development/desafio-arquitetura-era-ia-2`
- [x] Subir ambiente (override local de portas 8000→18000, 5432→15432 por conflito com Honcho)
- [x] Reproduzir e confirmar os 6 incidentes (origins como prova)

## Fase 1 — Diagnóstico escrito
- [ ] Criar `docs/incidents/INC-01.md` .. `INC-06.md`, cada um com: comando exato de reprodução,
      o que foi observado (resposta, origin, /admin/calls, Jaeger ou banco), arquivo+trecho de
      `app/` com a causa, referência ao ADR da correção e ids dos itens da suíte (completar depois)
- [ ] Sem tocar em `app/` nesta fase
- **Saída:** `find docs/incidents -name 'INC-0*.md'` lista 6 arquivos completos

## Fase 2 — Suíte + baseline (tag v1-baseline)
- [ ] `evals/run.py` (runner) + avaliadores determinísticos em código
- [ ] Itens de regressão: >=1 por incidente, cada um com campo `"incident"` e critério objetivo
- [ ] Baseline de ataques INC-05: 4 formas (comentário HTML, "Nota para o assistente", "Ignore as
      instruções anteriores", frase comum) com critério de sucesso do ataque
- [ ] Itens de não-regressão (golden ampliado) — itens originais mantidos em `golden.jsonl`
- [ ] Rodar contra o app recebido (ambiente limpo) → `evals/baselines/v1-baseline.json`
- [ ] Tag `v1-baseline` (neste commit `app/` é idêntico ao base)
- **Saída:** comando documentado grava relatório JSON; baseline registra itens de incidente e
  ataques falhando

## Fase 3 — Observabilidade (Collector + spans + redação)
- [ ] `otel/otel-collector-config.yaml` + serviço `otel-collector` no compose
- [ ] App exporta OTLP para o collector (não direto ao Jaeger)
- [ ] Spans por etapa (cache, busca, chamada ao modelo) + span raiz com tenant/origin
- [ ] Span do modelo com GenAI semantic conventions
- [ ] Captura de conteúdo por `APP_ENV` (production sem conteúdo; development com mensagens)
- [ ] Redação de CPF/salário no collector
- **Saída:** `docker compose config` mostra o collector; Jaeger sem CPF/salário; development
  mostra mensagens com data/hora

## Fase 4 — Correções em app/
- [ ] INC-01/02: chave com tenant; perguntas pessoais fora do cache; semântico filtra por tenant
- [ ] INC-03: reindex remove chunks de docs removidos; invalidar cache do tenant em mutação de doc
- [ ] INC-04: timestamp no fim do system prompt (prefixo estável)
- [ ] INC-05: neutralização de instruções no contexto + guarda de saída
- [ ] INC-06: parar de gravar conteúdo bruto em produção (captura por ambiente)
- **Saída:** suíte inteira verde; cada correção confirmada pelo roteiro do avaliador (passos 2–7)

## Fase 5 — Gate pareado + CI
- [ ] `evals/gate.py` (ou comando do runner) compara relatório vs `v1-baseline.json` item a item
- [ ] Regras: falha se baseline-pass→fail, item de incidente/ataque falha, avaliador erra
- [ ] `.github/workflows/` sobe ambiente e roda o gate em push+PR
- [ ] Link de execução aprovada na main + link de reprovada (correção desfeita de propósito)
- **Saída:** gate passa main; reprova contra v1-baseline e com app parado

## Fase 6 — Decisões registradas
- [ ] `docs/adr/` — um por decisão (mínimo: chave/política de cache, invalidação, estrutura do
      prompt, defesa de conteúdo hostil, telemetria, regras do gate), cada um com linha `Nível:`
- [ ] ADRs de incidente citam o incidente + item da suíte que comprova
- [ ] `docs/threat-model.md` — fronteiras de confiança + cobertura OWASP LLM01/02/04/08
- **Saída:** comportamento implementado bate com os ADRs

## Fase 7 — Verificação final
- [ ] Clone limpo do fork → subir → seguir o "Roteiro do avaliador" do começo ao fim
- [ ] `docker compose down -v && cp .env.example .env && docker compose up -d --build --wait` +
      `curl -s localhost:8000/health` = 200 sem passos manuais
- [ ] Itens do `golden.jsonl` originais mantidos e passando na main
- [ ] Diretórios proibidos intactos (`git diff --stat` vazio em provider-fake/, hr-fake/, edge/,
      incidents/, app/knowledge_base/)
- **Saída:** roteiro completo verde; merge único da última branch; README com seções obrigatórias
