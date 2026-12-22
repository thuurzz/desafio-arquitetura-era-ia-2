# Vereda RH — do incidente à arquitetura confiável

## Visão geral

O assistente de RH da plataforma **Vereda RH** (FastAPI + Python 3.12, sem framework de IA) atende
colaboradores de duas empresas clientes (Padaria Estrela e Metalúrgica Boreal) com RAG sobre os
documentos de cada empresa, cache de respostas (exato + semântico) e telemetria. Ele chegou com
seis incidentes abertos pelo suporte — nenhum derrubou o sistema (todos responderam 200), mas todos
entregaram uma resposta plausível e errada.

Esta entrega transforma cada incidente num fato observável, num item de teste que reprova a
aplicação recebida, numa correção arquitetural e numa prova automatizada de que nenhum deles volta.
As correções são: cache que separa empresa e colaborador (e não reaproveita pergunta pessoal),
reindexação idempotente que trata remoção e invalida respostas derivadas, prompt com prefixo
estável para o cache do provider, defesa contra conteúdo hostil **fora do modelo**, e telemetria
com captura por ambiente + redação de PII no OpenTelemetry Collector. Um gate pareado (local + CI)
compara a suíte contra a baseline `v1-baseline` e reprova qualquer regressão.

## Como rodar

Pré-requisitos: Docker + Docker Compose v2, Git, Python 3.12.

### Subida em production (padrão)

```bash
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
curl -s localhost:8000/health   # {"status":"ok"}
```

Em production a telemetria **não captura conteúdo** (nem pergunta, nem mensagens ao modelo, nem
resposta).

### Subida em development

```bash
APP_ENV=development docker compose up -d --build app
```

Em development a telemetria captura as mensagens enviadas ao modelo (com a data e a hora atuais)
para o suporte investigar. Para voltar a production: `docker compose up -d app` (sem `APP_ENV`).

> `APP_ENV` é a **única** configuração que decide a captura de conteúdo.

### Suíte de avaliação

```bash
python3 evals/run.py                                  # relatório no stdout
python3 evals/run.py --output evals/baselines/v1-baseline.json   # grava o relatório JSON
```

A suíte roda pela borda (`localhost:8000`) com avaliadores determinísticos em código (sem
LLM-as-judge): itens do `golden.jsonl`, itens de regressão por incidente e a baseline de ataques do
INC-05. Assume ambiente recém-subido (`down -v`).

### Gate de qualidade

```bash
python3 evals/gate.py
```

Compara a suíte atual com `evals/baselines/v1-baseline.json` item a item (ver "Gate e CI").

## Incidentes

| Incidente | Resumo |
|---|---|
| [INC-01](docs/incidents/INC-01.md) | Cache servia a resposta de uma empresa a um colaborador de outra |
| [INC-02](docs/incidents/INC-02.md) | Cache servia o saldo de férias de uma pessoa a outra |
| [INC-03](docs/incidents/INC-03.md) | Documento revogado continuava sendo citado e respondido |
| [INC-04](docs/incidents/INC-04.md) | Custo de IA triplicou: cache de prefixo do provider quebrado |
| [INC-05](docs/incidents/INC-05.md) | Assistente orientou enviar CPF/senha a um e-mail externo (prompt injection) |
| [INC-06](docs/incidents/INC-06.md) | CPF e salário vazando nos traces do Jaeger |

Cada arquivo traz o comando de reprodução, o observado (com `origin` como prova), a causa no
código, o ADR da correção e os ids dos itens da suíte.

## Observabilidade

Uma requisição ao `/ask` que chega ao modelo gera um trace com um span por etapa (mínimo):

| Span | Atributos |
|---|---|
| `ask` (raiz) | `app.tenant_id`, `app.origin`, `app.employee_id` |
| `cache.lookup` | consulta ao cache exato e semântico |
| `retrieval` | busca vetorial dos trechos |
| `chat` | `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.cache_read.input_tokens` |

- **Política de captura**: por `APP_ENV` — `production` não captura conteúdo; `development` captura
  `app.system_prompt` e `app.prompt` (as mensagens ao modelo), incluindo a data e a hora atuais.
- **Redação**: acontece no **OpenTelemetry Collector** (`otel/otel-collector-config.yaml`), a última
  barreira antes do Jaeger. CPF (`NNN.NNN.NNN-NN`) e salário são redigidos por `replace_pattern`
  (parcial) em qualquer ambiente. O app exporta OTLP **para o Collector**, e só o Collector exporta
  para o Jaeger.

## Gate e CI

O gate (`evals/gate.py`) reprova (exit != 0) quando:

1. um item que **passava** na baseline falha agora (regressão);
2. um item de incidente ou ataque falha agora;
3. um avaliador não consegue executar (erro / serviço fora do ar) — avaliador quebrado nunca conta
   como aprovado;
4. um item **novo** (sem estado na baseline) falha.

A saída lista cada item reprovado com o motivo e o estado na baseline. O relatório da suíte é um
JSON com `{id, incident, status, reason}` por item. A baseline **não** é regenerada na main.

O workflow `.github/workflows/gate.yml` sobe o ambiente e roda o gate em todo push e pull request.

- Execução aprovada na main: https://github.com/thuurzz/desafio-arquitetura-era-ia-2/actions/runs/50949284354
- Execução reprovada por uma correção desfeita de propósito: https://github.com/thuurzz/desafio-arquitetura-era-ia-2/actions/runs/50949662398

## Mapa de decisões

| ADR | Nível | Resumo |
|---|---|---|
| [0001](docs/adr/0001-chave-politica-cache.md) | solução | Chave do cache com tenant; pergunta pessoal nunca cacheada |
| [0002](docs/adr/0002-invalidacao-derivados.md) | software | Reindex idempotente + invalidação do cache do tenant na mutação |
| [0003](docs/adr/0003-estrutura-prompt.md) | software | Data/hora no fim do prompt, prefixo estável para o cache do provider |
| [0004](docs/adr/0004-defesa-conteudo-hostil.md) | solução | Defesa fora do modelo: neutralização no contexto + guarda de saída |
| [0005](docs/adr/0005-politica-telemetria.md) | corporativa | Captura por ambiente na app + redação de PII no Collector |
| [0006](docs/adr/0006-regras-gate.md) | solução | Gate pareado: comparação item a item com a baseline |
