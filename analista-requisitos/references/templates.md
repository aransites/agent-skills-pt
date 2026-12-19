# Modelos de documentos

Grave em `docs/requisitos/`. Gere só o que a fase pede. Mantenha os IDs estáveis: nunca
reutilize um ID apagado.

## 1. Briefing (`00-briefing.md`)

```markdown
# Briefing: <nome do projeto>
- **Problema:** <1 a 2 frases, sem citar solução>
- **Público:** <quem usa, em que contexto, em que aparelho>
- **Proposta de valor:** <o que muda para o usuário>
- **Sucesso em 3 meses:** <número + prazo>
- **No escopo (MVP):** <lista curta>
- **Fora do escopo:** <lista curta>
- **Restrições:** <prazo, orçamento, hospedagem, tecnologia, legal>
- **Premissas:** <o que assumi; corrigir se errado>
- **Riscos:** <3 a 5 principais>
- **Decisões já tomadas:** <não rediscutir>
```

## 2. Requisitos (`01-requisitos.md`)

Formato que `scripts/req_lint.py` entende. Tipos: **RF** (funcional), **RN** (regra de
negócio), **RNF** (não funcional), **RC** (restrição).

```markdown
### RF-012 — Publicar poema
- **Prioridade:** Must
- **Descrição:** O sistema deve permitir que o usuário autenticado publique um poema com título e texto.
- **Aceite:**
  - Dado que estou logado, quando envio título (até 120 caracteres) e texto válidos, então o poema aparece no meu perfil em até 2 segundos.
  - Dado que o título está vazio, quando envio, então vejo a mensagem "Informe um título" ao lado do campo e nada é publicado.
- **Origem:** briefing, escopo
- **Depende de:** RF-003
- **Status:** proposto
```

Prioridade MoSCoW: **Must** (sem isso não lança), **Should** (importante, há contorno),
**Could** (desejável), **Won't** (fora desta versão, registrado).

Requisito não funcional bom tem número: "As páginas públicas devem carregar em até
3 s em 4G (LCP ≤ 2,5 s)". "Rápido" não é requisito.

## 3. História de usuário

```markdown
Como <papel>, quero <ação> para <benefício>.
Aceite: Dado <contexto>, quando <ação>, então <resultado observável>.
```

## 4. Matriz de permissões

```markdown
| Ação | Visitante | Membro | Moderador | Admin |
|---|---|---|---|---|
| Ler poema público | sim | sim | sim | sim |
| Publicar poema | não | sim | sim | sim |
| Ocultar poema de outro | não | não | sim | sim |
| Banir usuário | não | não | não | sim |
```

## 5. Dados (`02-dados.md`)

```markdown
### Entidade: poems
- **Chave:** id | **Únicas:** (user_id, slug)
- **Campos:** user_id (FK users, obrigatório), title (120, obrigatório), body (texto, obrigatório),
  status (rascunho|publicado|oculto), created_at, updated_at, deleted_at
- **Relações:** pertence a users; tem muitos comments
- **Ciclo de vida:** criado como rascunho; publicado; pode ser ocultado por moderação; exclusão lógica
- **Dados pessoais?** indireto (autoria). **Retenção:** enquanto a conta existir
- **Índices:** (user_id, created_at), (status, created_at)
```

## 6. Correções e melhorias (`05-correcoes-e-melhorias.md`)

Documento central. Formato lido por `furos_para_tarefas.py` e `mah_gate.py`: um título
`### F-### — Nome` e campos em negrito. **Correção** = obrigatória (requisito, norma ou
segurança); **Melhoria** = opcional (nunca Bloqueante nem Alto).

```markdown
## Correções

### F-007 — Sem recuperação de senha
- **Tipo:** Correção
- **Severidade:** Alto
- **Esforço:** M
- **Executor:** agente
- **Onde:** app/Controllers/Auth.php; app/Config/Routes.php
- **Evidência:** não há rota `/esqueci-senha`; nenhum requisito cobre o fluxo
- **Impacto:** quem esquece a senha perde a conta; suporte manual
- **Correção:** criar fluxo com token de uso único, validade de 1 h e e-mail transacional
- **Aceite:** Dado que informo meu e-mail cadastrado, quando peço a recuperação, então recebo um link que expira em 1 h e funciona uma única vez.
- **Verificação:** `ddev exec vendor/bin/phpunit --filter PasswordResetTest` e teste manual com e-mail real
- **Depende de:** F-002
- **Decisão do dono:** —
- **Status:** aberto
- **Evidência da correção:** (o agente cola aqui a saída real)
- **Verificação MAH:** (a MAH registra: aprovada | reprovada: motivo e passos)

## Melhorias

### F-015 — Dica de senha forte no cadastro
- **Tipo:** Melhoria
- **Severidade:** Baixo
- **Esforço:** P
- ...mesmos campos
```

**Regras do formato:** cada campo aparece **uma vez** por item (campo repetido reprova no
portão). Texto só entre parênteses, como "(agente cola aqui)", é placeholder e conta como
vazio. **Executor** é `agente` (padrão) ou `dono`: itens do dono (backup, teste em aparelho,
decisão jurídica) não entram na fila do agente. Achado novo da MAH entra como item F-###
com o título terminando em "(achado MAH-00X)".

Status: `aberto`, `em andamento`, `corrigido` (agente, com evidência), `verificado`
(só a MAH), `descartado` (com motivo). **Decisão do dono**: escreva a pergunta enquanto
estiver pendente; quando resolvida, comece o texto com "Resolvida:" e a resposta.

## 7. Decisão (ADR, `docs/DECISIONS.md`)

```markdown
### D-004 — Tempo real do chat por polling
- **Data:** 2026-12-18 | **Status:** aceita
- **Contexto:** hospedagem compartilhada sem processos longos
- **Decisão:** polling com intervalo adaptativo
- **Alternativas:** WebSocket (inviável na hospedagem), SSE (ocupa processo)
- **Consequências:** latência de até alguns segundos; custo por requisição
```

## 8. Plano de testes derivado

```markdown
| ID | Cobre | Passos | Resultado esperado | Tipo |
|---|---|---|---|---|
| T-012-1 | RF-012 | logado, enviar título e texto válidos | poema no perfil em ≤ 2 s | feature |
| T-012-2 | RF-012 | enviar título vazio | mensagem de erro ao lado do campo | feature |
```

## 9. Tarefas para o agente de código (`07-tarefas-agente.md`)

Não escreva à mão: gere com `python3 scripts/furos_para_tarefas.py`. O arquivo traz as
regras gerais, as tarefas em ordem (severidade, dependência, esforço), cada uma com
Contexto, Fazer, Não fazer, Aceite, Verificar, Ao terminar e um prompt pronto para colar.
Seções finais: seguradas por dependência, aguardando decisão do dono, incompletas e ciclos.

## 10. Checklist de lançamento

```markdown
- [ ] Debug desligado, `.env` de produção revisado, segredos fora do repositório
- [ ] HTTPS, cookies seguros, cabeçalhos, páginas 404/403/500
- [ ] Backup automático e restauração testada
- [ ] E-mail transacional (SPF, DKIM, DMARC) testado
- [ ] Privacidade, termos e cookies publicados
- [ ] Conteúdo inicial publicado; denúncia e moderação funcionando
- [ ] Acessibilidade verificada (teclado, contraste, zoom 200%)
- [ ] Teste de usabilidade com 3 pessoas feito
- [ ] Monitoramento e alerta de queda
- [ ] Plano de rollback e canal de suporte definidos
```

## 11. Relatório final (1 página, `99-relatorio.md`)

```markdown
# Relatório: <projeto> (<data>)
**Fase:** <ideia | em desenvolvimento | pronto | no ar>  **Modo:** <descoberta | auditoria>
**Veredito da MAH:** <aprovado | com ressalvas | reprovado> (ver `06-parecer-mah.md`)
**Resumo em 3 linhas:** <onde está, o que impede lançar, o que mais vale a pena fazer>
## 10 maiores furos
<F-IDs com tipo e severidade, em uma linha cada>
## Decisões que dependem de você
<lista com a minha recomendação e a alternativa>
## Próximos passos (ordem)
1. … 2. … 3. …
```

## 12. Parecer da MAH (`06-parecer-mah.md`)

Modelo em `references/mah-qa.md`, seção "Modelo do parecer".
