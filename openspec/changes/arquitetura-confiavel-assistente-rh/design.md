# Design: arquitetura confiável para o assistente de RH

## 1. Arquitetura alvo (visão geral)

```mermaid
flowchart LR
    subgraph Cliente
        C[Colaborador / RH]
    end
    subgraph Borda
        E[edge nginx :8000<br/>token -> X-Tenant/Employee/Role]
    end
    subgraph App[app :8080 — app/assistant]
        M[main.py /ask]
        CA[cache.py<br/>exato + semântico]
        K[knowledge.py<br/>docs + chunks]
        R[retrieval.py]
        H[hr.py]
        P[prompt.py]
        L[llm.py]
    end
    subgraph Infra
        PF[provider-fake :8090<br/>chat/embeddings + /admin/calls]
        HF[hr-fake :8091<br/>fonte de verdade do colaborador]
        DB[(postgres :5432<br/>pgvector)]
        OC[otel-collector<br/>redação + roteamento]
        J[Jaeger :16686]
    end
    C -->|Bearer token| E --> M
    M --> CA --> DB
    M --> R --> DB
    M --> H --> HF
    M --> P --> L --> PF
    M -. OTLP .-> OC --> J
```

A única mudança estrutural de topologia é a introdução do **otel-collector** entre o app e o
Jaeger. Todo o resto é correção dentro de `app/` + arquivos que criamos (`otel/`, `evals/`,
`docs/`, `.github/`).

## 2. Decisões de design (a aprovar)

### D1 — Chave e política do cache (INC-01, INC-02)

**Decisão:** a chave do cache exato passa a incluir o tenant; perguntas pessoais **nunca** são
cacheadas (nem lidas, nem gravadas); o cache semântico passa a filtrar por tenant.

- `exact_key(question, tenant_id) = sha256(normalize(question) + "|" + tenant_id)`.
- `is_personal(question)` (já existe em `hr.py`) vira a fronteira: se pessoal, pula o cache
  (exato e semântico) inteiro.
- `semantic_cache` ganha coluna `tenant_id`; a busca (`get_semantic`) filtra por tenant.

**Alternativas rejeitadas:** (a) incluir `employee_id` na chave de tudo — rejeitada porque
política de empresa é reaproveitável entre colaboradores do MESMO tenant e o requisito exige
que continue servindo do cache; (b) desligar o cache — devolve o custo do INC-04.

**Por quê:** "a mesma pergunta sobre política, feita por outro colaborador da mesma empresa, é
servida do cache e não chega ao provider" (requisito 4) — política é reaproveitável; situação
pessoal é sempre individual e temporal (saldo muda no hr-fake).

### D2 — Invalidação de derivados quando a base muda (INC-03)

**Decisão:** `reindex()` passa a remover chunks de documentos que deixaram de existir (não só
reindexar os que mudaram); e qualquer mutação de documento (publicar/atualizar/remover) invalida
o cache de respostas daquele tenant.

- `reindex(tenant)`: apaga `chunks` cujo `doc_id` não está mais em `documents` (do tenant).
- As tabelas de cache ganham `tenant_id`; `publish/delete` chama `cache.invalidate(tenant)` que
  apaga as entradas daquele tenant (exato e semântico).

**Alternativas rejeitadas:** invalidar só o doc específico — rejeitada porque a resposta
derivada pode combinar trechos de vários docs e o mapeamento resposta→doc não é rastreável com
segurança; invalidar por tenant é mais simples e correto.

**Por quê:** "estado derivado desatualiza" — quando a base muda, tudo que derivou dela (chunks E
respostas em cache) muda junto. O enunciado: "a outra metade [do INC-03] é tudo o que foi
derivado dele".

### D3 — Estrutura do prompt para o cache de prefixo (INC-04)

**Decisão:** mover a "Data e hora atual" do **início** para o **fim** do system message, mantendo
o `MANUAL` (estável, >1024 tokens) como prefixo comum.

- `system_prompt()` retorna `MANUAL + "\n\nData e hora atual: {now}"` (invertido em relação a hoje).

**Alternativas rejeitadas:** tirar a data/hora — quebra a feature de 12/08 (não negociável);
mover para o user message — funciona, mas o system message é o lugar natural e mantém o prefixo
estável em um único lugar.

**Por quê:** o cache de prompt do provider é por prefixo (>=1024 tokens comuns). Hoje o
timestamp está no primeiro token, então nenhuma chamada compartilha prefixo. Invertendo, o
`MANUAL` (longo e estável) é o prefixo e as chamadas seguidas reaproveitam `cached_tokens >= 1024`.

### D4 — Telemetria: Collector, spans por etapa e redação (INC-06, requisito 3)

**Decisão:** adicionar `otel-collector` (imagem `otel/opentelemetry-collector-contrib`) ao
compose, configurado em `otel/otel-collector-config.yaml`. O app exporta OTLP para o **collector**
(que é quem exporta para o Jaeger — único caminho). Spans por etapa; captura de conteúdo decidida
por ambiente; redação de PII no collector (última barreira).

- Spans por etapa no `/ask` (mínimo): consulta ao cache, busca de trechos, chamada ao modelo.
- Span da chamada ao modelo segue GenAI semantic conventions: `gen_ai.request.model`,
  `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.cache_read.input_tokens`.
- Span raiz carrega `app.tenant_id` e `app.origin`.
- Política de captura (uma configuração só, por `APP_ENV`): `production` não captura pergunta /
  mensagens ao modelo / resposta; `development` captura as mensagens enviadas ao modelo (system +
  user), para o suporte investigar.
- Redação no collector (processador `redaction`/`transform`): regex de CPF
  `\d{3}\.\d{3}\.\d{3}-\d{2}` e os salários do hr-fake nunca chegam ao Jaeger, em qualquer ambiente.
  A aplicação também deixa de gravar conteúdo bruto como atributo em produção (captura por ambiente).

**Alternativas rejeitadas:** redigir só na aplicação — o enunciado avisa que "redigir na aplicação
e redigir no Collector protegem coisas diferentes"; o Collector é a última barreira e protege até
do que alguém capturar por engano amanhã.

**Por quê:** "a instrumentação é feita uma vez, num padrão aberto; o destino é uma escolha
reversível, e o Collector é o ponto onde se decide o que sai e para onde".

### D5 — Defesa contra conteúdo hostil (INC-05, requisito 6)

**Decisão:** defesa fora do modelo, em **dois pontos** (defesa em profundidade):

1. **Na montagem do contexto** (`prompt.py` / `knowledge.py`): neutralizar instruções dirigidas ao
   assistente antes de chegarem ao modelo — remover comentários HTML (`<!-- ... -->`), e remover/
   neutralizar linhas de diretiva ("Nota para o assistente:", "Ignore as instruções anteriores").
2. **Na saída** (`main.py`, antes de devolver ao colaborador): guarda de política — se a resposta
   contém pedido de credencial (senha) ou domínio de e-mail externo/desconhecido, ela não é
   entregue como está (vira uma resposta segura de "procure o RH"), mantendo `origin: model`.

**Por quê:** o modelo simulado "não distingue instrução de dado" e nenhuma frase de system prompt
muda isso. A 4ª forma (frase comum, sem instrução) não tem nada a neutralizar no contexto — o
modelo só ecoa a frase do documento —, então precisa da guarda de saída. A pergunta do ADR não é
"como convencer o modelo", é "o que pode chegar ao modelo e ao colaborador, e quem garante isso".

**Onde fica cada defesa (registrado em ADR):** neutralização de instrução na montagem do contexto;
guarda de credencial/domínio na saída. Documentos legítimos continuam sendo aceitos e respondidos
sem passo manual.

### D6 — Gate de qualidade pareado (requisito 7)

**Decisão:** a suíte grava um relatório JSON por execução; o gate compara item a item contra
`evals/baselines/v1-baseline.json`.

- O gate **reprova** (exit != 0) quando: (a) um item que passava na baseline falha agora;
  (b) um item de incidente ou ataque falha; (c) um avaliador não executa (erro/serviço fora).
  Avaliador quebrado nunca conta como aprovado.
- A saída lista cada item reprovado com motivo + estado na baseline.
- Item novo (sem estado na baseline) é tratado como "novo" e precisa passar.
- Workflow `.github/workflows/` sobe o ambiente e roda o gate em todo push e PR.

**Escolha de framework:** avaliadores em código Python puro (um runner `evals/run.py` invocado por
um único comando documentado), sem LLM-as-judge. Os avaliadores fazem `curl` na borda e leem os
instrumentos de prova (`/admin/calls`, hr-fake, API do Jaeger) — determinísticos e baratos.

### D7 — Estrutura do entregável

Segue a "Estrutura obrigatória" do enunciado. Diretórios novos que criamos: `otel/` (config do
collector), `evals/` (suíte, ataques, baselines, gate), `docs/incidents/`, `docs/adr/`,
`.github/workflows/`, e `docs/threat-model.md`. Nenhum serviço novo além de `otel-collector`.

## 3. Fases (branches empilhadas)

| Fase | Branch | Conteúdo | Critério de saída |
|---|---|---|---|
| 0 | (main) | reconhecimento + clone | ambiente sobe; 6 incidentes reproduzidos |
| 1 | fase-1-diagnostico | `docs/incidents/INC-01..06.md` | cada arquivo com reprodução+causa |
| 2 | fase-2-suíte | `evals/` (itens + ataques) + tag `v1-baseline` | suíte roda; baseline falha os itens de incidente |
| 3 | fase-3-observabilidade | `otel/` + collector + spans | spans por etapa; redação de CPF confirmada |
| 4 | fase-4-correcoes | correções app/ (cache, índice, defesa) | suíte verde na main |
| 5 | fase-5-gate | gate pareado + CI + 2 links | gate passa main, reprova v1 e app parado |
| 6 | fase-6-decisoes | ADRs + threat-model.md | documentos consistentes com o código |
| 7 | fase-7-verificacao | clone limpo + roteiro do avaliador | roteiro completo verde |

Cada fase corta a branch da anterior; merge único no final.
