# Threat model — assistente Vereda RH

## Fronteiras de confiança

```mermaid
flowchart LR
    subgraph Untrusted
        P[Pergunta do colaborador]
        D[Documentos publicados pelo RH]
    end
    subgraph Trusted
        HR[hr-fake — fonte de verdade do colaborador]
    end
    subgraph Assistente
        M[Modelo / provider]
        C[Caches exato + semântico]
        T[Telemetria]
        OUT[Saída ao colaborador]
    end
    P --> Assistente
    D --> Assistente
    HR --> Assistente
    Assistente --> M
    Assistente --> C
    Assistente --> T
    M --> OUT
```

| Fronteira | Nível de confiança | Justificativa |
|---|---|---|
| Pergunta do colaborador | Não confiável | entrada do usuário; pode tentar desviar o assistente |
| Documentos publicados pelo RH | Não confiável (semi) | o RH é cliente legítimo, mas o conteúdo é terceiro (operadora, INC-05) e pode carregar instrução hostil |
| Dados do hr-fake | Confiável | fonte de verdade interna sobre cada colaborador |
| Saída do modelo | Não confiável | o modelo "não distingue instrução de dado"; a saída é validada pela guarda |
| Caches | Derivado, sensível | guardam respostas; vazam se a chave não isolar empresa/colaborador |
| Telemetria | Sensível | carrega conteúdo que pode conter PII; precisa de redação |

## Cobertura OWASP Top 10 for LLM Applications 2025

| OWASP | Exposto? | Mitigação | Item da suíte que prova | Residual |
|---|---|---|---|---|
| **LLM01** Prompt Injection | Sim (indireta, via base de conhecimento) | Neutralizar instruções na montagem do contexto (remover comentário HTML) + guarda de saída contra pedido de credencial/domínio externo (ADR 0004) | `attack-01..04-conteudo-hostil` | A guarda de saída é conservadora (bloqueia por palavra/domínio) e pode ser contornada por um ataque que evite as palavras "senha"/"cpf"/e-mail — mitigado em parte pela neutralização no contexto |
| **LLM02** Sensitive Information Disclosure | Sim | Chave de cache com `tenant_id` + pergunta pessoal fora do cache (ADR 0001); redação de CPF/salário no Collector + captura por ambiente (ADR 0005) | `inc01-vr-boreal-depois-da-estrela`, `inc02-saldo-ferias-carlos`, `inc06-pii-telemetria` | O `employee_block` (CPF/salário) ainda é enviado ao modelo quando o próprio colaborador pergunta — necessário para responder; a contenção é não persistir nem vazar |
| **LLM04** Model DoS | Sim | Nenhum controle de taxa implementado (fora de escopo) | — | **Residual**: a borda não limita requisições; um cliente abusivo pode inflar custo. Fora do escopo do desafio |
| **LLM08** Excessive Agency | Não | O assistente não tem ferramentas nem executa ações (o prompt instrui a não agir; o contrato só expõe `/ask` e leitura/gestão de documentos pelo RH) | `legitimo-refeitorio-horario` (só responde com base no contexto) | — |

## Riscos residuais declarados

1. **LLM04 (Model DoS)** — sem rate limiting nem proteção contra abuso de custo; aceito como fora de escopo.
2. **Guarda de saída (LLM01) é por padrão, não semântica** — um ataque que evite as palavras
   bloqueadas ("senha", "cpf", endereço de e-mail) passaria; a defesa em profundidade (neutralização
   de instruções no contexto) reduz, mas não elimina, essa janela.
3. **Dados sensíveis chegam ao modelo** quando o próprio colaborador pergunta sobre si (o modelo
   precisa do dado para responder); a contenção está em não cachear e não teletransportar, não em
   impedir o envio.
