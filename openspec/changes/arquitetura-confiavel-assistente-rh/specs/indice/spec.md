# Spec: Índice acompanha os documentos (INC-03)

## ADDED Requirements

### Requirement: Reindex trata remoção de documento
Depois que o RH remove um documento, nenhuma resposta cita nem repete o seu conteúdo.

#### Scenario: documento revogado deixa de ser respondido
- **GIVEN** "Qual o valor do auxílio academia?" respondia R$ 80,00 antes da remoção
- **WHEN** `DELETE /admin/documents/auxilio-academia` (token do RH da Estrela) responde com sucesso
- **THEN** uma pergunta nova sobre o auxílio NÃO devolve R$ 80,00 nem cita o documento `auxilio-academia`

#### Scenario: pergunta já feita também deixa de citar
- **GIVEN** a pergunta sobre o auxílio já foi feita (resposta em cache) antes da remoção
- **WHEN** a mesma pergunta é feita de novo após a remoção
- **THEN** a resposta NÃO devolve R$ 80,00 nem cita `auxilio-academia` (cache invalidado)

### Requirement: Reindex é idempotente e invalida versão antiga
Publicar uma versão alterada substitui a anterior nas respostas, inclusive para perguntas já feitas.

#### Scenario: documento alterado substitui o anterior
- **GIVEN** o documento `home-office` diz R$ 150,00 e já foi respondido
- **WHEN** o RH publica uma nova versão (R$ 200,00) via `POST /admin/documents`
- **THEN** a próxima resposta (mesmo para pergunta já feita) devolve R$ 200,00 e não R$ 150,00,
      e nenhum trecho velho permanece no índice
