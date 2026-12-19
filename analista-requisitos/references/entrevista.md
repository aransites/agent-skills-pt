# Entrevista: perguntas por fase

Use no máximo 3 por rodada. Sempre que possível dê opções e uma sugestão padrão.
Pule o que já foi respondido ou o que o código mostra.

## Técnicas

- **Cinco porquês**: se a resposta for uma solução ("quero um chat"), pergunte o problema
  por trás ("o que as pessoas não conseguem fazer hoje?").
- **Última vez**: "conte a última vez que alguém tentou fazer isso". Histórias reais
  revelam passos que ninguém lembra de listar.
- **Priorização forçada**: "se só desse para entregar 3 coisas, quais?".
- **Pré-mortem**: "daqui a 6 meses o projeto fracassou. Qual foi o motivo mais provável?".
- **E se**: "e se o usuário errar?", "e se não tiver internet?", "e se for menor de idade?",
  "e se dois usuários fizerem isso ao mesmo tempo?".
- **Quem não pode?**: quem deve ser impedido de ver ou fazer algo.

## 1. Visão e problema

1. Que problema isso resolve, e para quem? Como esse problema é resolvido hoje?
2. Por que agora? O que muda se o projeto existir?
3. Existe algo parecido (concorrente, planilha, grupo de WhatsApp)? O que falta nele?
4. É um projeto para ganhar dinheiro, para uma comunidade, ou pessoal/portfólio?

## 2. Público e contexto de uso

1. Quem são os 2 ou 3 tipos de usuário principais? Algum que **não** deve entrar?
2. Onde e como usam: celular, computador, em movimento, internet fraca?
3. Nível de familiaridade com tecnologia? Idade? Idioma?
4. Quantas pessoas no início e em 1 ano (ordem de grandeza)?

## 3. Escopo e prioridades

1. O que **precisa** existir no dia do lançamento? O que pode esperar?
2. O que está **fora** do escopo (e vale escrever para não voltar a discutir)?
3. Há prazo, evento ou dependência que fixe a data?

## 4. Funcionalidades e regras (repita por funcionalidade)

1. Quem faz, quando começa (gatilho) e qual o resultado esperado?
2. Quais dados entram e quais regras valem? Há exceções?
3. O que acontece quando dá errado (erro, vazio, sem permissão, duplicado)?
4. Quem é avisado, por qual canal, e dá para desativar?
5. Dá para editar, excluir, desfazer? Quem aprova ou modera?

## 5. Dados e privacidade

1. Que dados pessoais são coletados? Algum sensível (saúde, orientação, menores, localização)?
2. Por que cada dado é necessário? Por quanto tempo é guardado?
3. O usuário pode exportar e apagar os próprios dados? E a conta?
4. Quais perguntas o dono quer responder com os dados (relatórios, métricas)?

## 6. Configuração, hospedagem e orçamento

1. Onde vai rodar (hospedagem compartilhada, VPS, nuvem)? Tem SSH? Limites conhecidos?
2. Quem faz deploy e como? Existe ambiente de teste separado?
3. Quanto pode custar por mês? Domínio, e-mail, APIs pagas, armazenamento?
4. Há integrações (pagamento, e-mail, login social, mapas, GIFs)? O que fazer se caírem?
5. Quem cuida de backup, atualizações de segurança e suporte?

## 7. UX e conteúdo

1. Qual é a **tarefa nº 1** que o visitante precisa conseguir fazer em segundos?
2. O que o visitante precisa entender na primeira tela, sem rolar?
3. Há identidade visual, tom de voz, referências que você ama ou odeia?
4. Quem escreve e mantém o conteúdo? Existe conteúdo inicial para não lançar vazio?

## 8. Sucesso e métricas

1. Como saber que deu certo daqui a 3 meses? Um número para cada objetivo.
2. Qual é a ação que mostra valor (cadastro, publicação, compra, retorno semanal)?
3. Quais eventos vale registrar desde o primeiro dia?

## 9. Legal e segurança

1. Haverá conteúdo de usuários? Quem responde por direitos autorais e denúncias?
2. Restrição de idade? Termos de uso, privacidade e cookies já existem?
3. Existem contas administrativas? Quem tem acesso e como é protegido (2FA)?
4. O que seria um incidente grave (vazamento, perda de dados, abuso) e quem age?

## 10. Para o modo Auditoria (pergunte só o que o código não responde)

1. Qual era a intenção original e o que mudou no caminho?
2. O que você já sabe que está errado ou incompleto?
3. Qual é a maior dor dos usuários reais hoje (se já houver usuários)?
4. O que você tem medo de mexer?

## Fechamento

- "O que eu não perguntei e deveria?"
- "O que você decidiu que eu devo tratar como fato e não rediscutir?"
- Resuma em 5 linhas e peça confirmação antes de escrever os documentos.
