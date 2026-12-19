# Checklists de furos

Para cada item não atendido, abra um furo (F-001, F-002…) com severidade, evidência,
impacto e correção. Item que não se aplica ao projeto: registre "N/A" com o motivo.

## A. Produto e escopo

- Problema e público descritos em poucas frases, sem citar solução.
- Sucesso mensurável (número e prazo). Fora de escopo escrito. MVP definido.
- Dependências externas e plano B. Modelo de custo e, se houver, de receita.

## B. Funcional e regras de negócio

- **CRUD completo por entidade**: criar, ver, listar, editar, excluir, restaurar, buscar,
  filtrar, ordenar, paginar. Qual está faltando?
- **Papéis e permissões** em matriz (papel × ação). Visitante, membro, moderador, admin.
- **Estados de tela**: vazio, carregando, erro, offline, sem permissão, sucesso, parcial.
- **Ciclo da conta**: cadastro, e-mail verificado, login, "esqueci a senha", troca de
  e-mail e senha, sessões ativas, 2FA, exclusão ou anonimização.
- **Notificações**: quais eventos, canal, preferências, como descadastrar.
- **Moderação e abuso**: denúncia, bloqueio, spam, limites de taxa, banimento e recurso.
- **Concorrência**: dois usuários editando o mesmo item? Duplo clique cria duplicado?
- Limites e cotas (tamanho, quantidade, frequência). Fuso horário e idioma.
- Ações destrutivas têm confirmação ou desfazer. Exportação e importação, se fizerem sentido.
- Regras de negócio com exceções escritas ("e se for menor de idade?", "e se o autor
  sair da plataforma?").

## C. Dados

- Cada entidade com chave, unicidade, chaves estrangeiras e índices coerentes com as consultas.
- Campos obrigatórios e opcionais, enums, valores padrão; dinheiro em decimal; datas em UTC.
- Exclusão lógica ou física decidida; `created_at`, `updated_at`, `deleted_at` onde couber.
- Charset `utf8mb4` e collation corretos (acentos e emoji).
- **LGPD**: dados pessoais e sensíveis classificados; base legal; finalidade; retenção;
  exportação e exclusão a pedido do titular; contato do encarregado.
- Qualidade: validação no servidor, duplicidade, normalização (e-mail em minúsculas).
- Backup com **restauração testada**. Migrações reversíveis e dados de exemplo (seeds).
- Perguntas que o dono quer responder com dados e eventos que as alimentam (funil:
  visita, cadastro, ativação, retorno). Analytics sem dados pessoais desnecessários.

## D. Configuração e operação

- Ambientes dev, teste e produção com paridade razoável. `.env.example` completo; nenhum
  segredo no repositório; `.env` no `.gitignore`.
- Produção com debug desligado, erros em log (nunca na tela), páginas 404, 403 e 500 amigáveis.
- HTTPS e redirecionamento; cookies `Secure`, `HttpOnly`, `SameSite`; CSP e demais cabeçalhos.
- Limites do PHP/servidor (`upload_max_filesize`, `post_max_size`, memória, timeout).
- E-mail transacional: SMTP real, SPF, DKIM, DMARC, remetente, tratamento de rejeição.
- Tarefas agendadas (cron): o que roda, o que acontece se falhar, como reexecutar.
- Logs com nível e rotação, sem dados pessoais. Monitoramento de disponibilidade e de erros.
- Deploy documentado com **plano de rollback** e migração de banco no processo.
- Limites da hospedagem (CPU, processos, sem SSH, cron mínimo) compatíveis com o desenho.
- Desempenho básico: imagens otimizadas, cache, compressão, consultas sem N+1.
- SEO básico: `title`, `meta description`, `canonical`, `robots.txt`, sitemap, Open Graph.
- Custos recorrentes listados (domínio, hospedagem, e-mail, APIs, armazenamento).
- Versões de PHP/Node suportadas e rotina de atualização de segurança.

## E. Segurança e legal

- Autenticação e autorização em **toda** rota; teste de acesso a recurso de terceiro (IDOR).
- Proteção contra CSRF, XSS, injeção de SQL; limite de tentativas de login e de ações.
- Senhas com hash forte; mensagens que não revelam se o e-mail existe; recuperação segura.
- Upload seguro (tipo real do arquivo, tamanho, nome aleatório, fora da pasta pública).
- Política de privacidade, termos de uso, aviso de cookies e consentimento quando exigido.
- Conteúdo de usuários: direitos autorais, canal de denúncia e remoção, restrição de idade.
- Trilha de auditoria para ações administrativas. Plano de resposta a incidentes.

## F. Acessibilidade (WCAG 2.2 AA, resumo)

- Contraste mínimo 4,5:1 no texto comum; 3:1 em texto grande e componentes de interface.
- Tudo operável por teclado, foco visível, ordem lógica, sem armadilha de foco.
- Imagens com `alt`; campos com `label`; erros de formulário identificados em texto.
- Alvos de toque de pelo menos 24px (ideal 44px). Zoom de 200% sem quebrar.
- Respeita `prefers-reduced-motion`. Não depende só de cor para informar.

## G. Qualidade do documento de requisitos

- **Ambíguo**: palavras vagas sem métrica (rápido, fácil, intuitivo, seguro, moderno).
- **Incompleto**: sem prioridade, sem critério de aceite, sem dono, sem tratamento de erro.
- **Inconsistente**: dois requisitos que se contradizem; termos diferentes para a mesma coisa.
- **Inverificável**: não dá para escrever um teste que passe ou falhe.
- **Composto**: um requisito com vários "e" (divida em um comportamento por requisito).
- **Solução disfarçada**: "usar MySQL" ou "usar React" é restrição, não requisito.
- **Sem rastreabilidade**: não se sabe de onde veio nem o que o testa.

## H. Entrega e lançamento

- "Pronto para começar" e "Pronto" (Definition of Ready e of Done) escritos.
- Critérios de aceite viram casos de teste; há dados de teste e ambiente de teste.
- Plano de lançamento (quem usa primeiro, como reverter), conteúdo inicial publicado.
- Canal de suporte e feedback definido, com responsável e prazo de resposta.
