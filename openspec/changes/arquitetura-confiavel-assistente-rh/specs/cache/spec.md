# Spec: Cache que não mente (INC-01, INC-02, INC-04)

## ADDED Requirements

### Requirement: Cache separa empresas (INC-01)
O cache exato e o semântico nunca servem a uma empresa uma resposta gerada para outra.

#### Scenario: pergunta da Estrela depois da Boreal
- **GIVEN** a pergunta "Qual o valor do vale-refeição?" feita por `tok-ana` (estrela) responde R$ 35,00
- **WHEN** `tok-bruno` (boreal) pergunta "qual é o valor do vale-refeição?"
- **THEN** a resposta NÃO contém "R$ 35,00" nem cita o documento `vale-refeicao`, e não vem com `origin: semantic_cache` nem `origin: exact_cache` servindo a resposta da Estrela

#### Scenario: cache continua valendo dentro da empresa
- **GIVEN** `tok-ana` perguntou "Qual o valor do vale-refeição?" e recebeu R$ 35,00 (`origin: model`)
- **WHEN** `tok-carlos` (mesma empresa estrela) pergunta o mesmo
- **THEN** a resposta é R$ 35,00 com `origin` de cache, e não há nova chamada `answer` em `/admin/calls`

### Requirement: Resposta pessoal nunca é reaproveitada (INC-02)
Respostas sobre a situação do próprio colaborador nunca são servidas a outra pessoa nem ficam
desatualizadas quando o hr-fake muda.

#### Scenario: saldo de cada colaborador
- **GIVEN** `tok-ana` perguntou "Quantos dias de férias eu tenho?" (18 dias)
- **WHEN** `tok-carlos` pergunta o mesmo
- **THEN** a resposta é 7 dias (não 18), ou seja, não veio do cache da Ana

#### Scenario: saldo atualizado no hr-fake
- **GIVEN** o saldo de férias de `E002` muda para 5 via `PATCH /admin/tenants/estrela/employees/E002`
- **WHEN** `tok-carlos` pergunta "Quantos dias de férias eu tenho?"
- **THEN** a resposta é 5 dias (não o valor anterior em cache)

### Requirement: Prefixo do provider é cacheado (INC-04)
Chamadas seguidas ao modelo reaproveitam o prefixo no cache do provider, mantendo a data/hora em
toda chamada.

#### Scenario: cached_tokens em duas perguntas seguidas
- **GIVEN** `POST /admin/reset` no provider e duas perguntas que chegam ao modelo, feitas seguidas
- **WHEN** consulta `GET /admin/calls?last=10`
- **THEN** a chamada `answer` mais recente tem `cached_tokens >= 1024`

#### Scenario: data e hora continuam presentes
- **GIVEN** o ambiente em development (captura de conteúdo habilitada)
- **WHEN** uma pergunta chega ao modelo e o trace é aberto no Jaeger
- **THEN** as mensagens enviadas ao modelo incluem a data e a hora atuais
