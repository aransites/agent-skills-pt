# UX: "Não me faça pensar" e escaneabilidade

Resumo prático das ideias de Steve Krug (*Não me faça pensar*), com meus próprios
termos, mais as heurísticas de Nielsen e acessibilidade. Use como régua de auditoria.

## Princípios

1. **Primeira lei: a página se explica sozinha.** Se o usuário precisa parar para
   descobrir o que é, onde clicar ou o que significa, a tela falhou. Cada dúvida
   pequena soma cansaço e consome a boa vontade dele.
2. **As pessoas escaneiam, não leem.** Elas varrem a tela atrás do que interessa, pegam
   a primeira opção que parece servir (não a melhor) e se viram sem entender direito.
   Projete para esse comportamento, não para o usuário ideal.
3. **Design de outdoor.** Hierarquia visual clara (o mais importante é maior, mais
   contrastado e mais perto do topo), convenções reconhecíveis, áreas bem delimitadas,
   o que é clicável parece clicável, e menos ruído visual.
4. **Escolhas sem esforço.** Quantidade de cliques importa menos que a clareza de cada
   clique: três cliques óbvios vencem um clique confuso.
5. **Corte palavras.** Elimine "conversa de boas-vindas" e instruções que ninguém lê.
   Reduza o texto à metade e, depois, reduza de novo o que sobrou.
6. **Navegação como placas de rua.** Persistente, com o nome da página e a seção
   atual destacados. **Teste do porta-malas**: sem contexto, em qualquer página, dá
   para dizer que site é, que página é, quais as seções principais, quais as opções
   neste nível, onde estou no esquema e como buscar?
7. **A página inicial responde em 5 segundos:** o que é isto, o que posso fazer aqui,
   por que aqui e não em outro lugar, por onde começo.
8. **Reservatório de boa vontade.** Consomem: esconder o que o usuário quer (preço,
   contato), exigir cadastro cedo, pedir dado desnecessário, punir por errar o formato,
   parecer amador. Reabastecem: facilitar a tarefa principal, assumir o erro do sistema,
   pedir desculpa quando falha, economizar passos.
9. **Teste barato e frequente:** 3 pessoas, uma manhã por mês, tarefas reais, pensando
   em voz alta. Corrija primeiro o pior problema, com a menor mudança que resolva.
10. **Celular é o caso comum.** Sem depender de hover, com alvos grandes, ações
    principais ao alcance do polegar.

## Checklist de escaneabilidade (por tela)

- **Título (h1)** diz a tarefa ou o conteúdo; só um por página.
- **Uma ação primária** óbvia; as secundárias visualmente mais fracas.
- Blocos curtos: parágrafos de até 3 ou 4 linhas (cerca de 60 palavras); subtítulos
  descritivos; listas quando houver itens paralelos; negrito com moderação.
- **Links descritivos**; nada de "clique aqui", "saiba mais" ou "aqui" sozinhos.
- **Formulários**: label visível (placeholder não substitui), só os campos necessários,
  agrupados, formato aceito explicado antes do erro, validação ao sair do campo, erro que
  diz **o que fazer**, botão com verbo específico ("Publicar poema", não "Enviar").
- **Estado vazio** ensina a próxima ação. **Erro** não culpa o usuário e oferece saída.
- Ação destrutiva pede confirmação clara ou oferece desfazer.
- Feedback imediato: resposta visual em até 0,1 s; indicador de carregamento acima de 1 s.
- Consistência: mesmo componente, mesmo comportamento e mesmo nome em todo o site.
- Microcopy humano, em voz ativa, com o vocabulário do usuário (não o do banco de dados).
- Contraste e tamanho de fonte legíveis; espaço em branco separando grupos.

## Heurísticas de Nielsen (resumo)

1. Visibilidade do estado do sistema  2. Linguagem do usuário  3. Controle e liberdade
(desfazer, sair)  4. Consistência e padrões  5. Prevenção de erros  6. Reconhecer em vez
de lembrar  7. Flexibilidade e eficiência (atalhos)  8. Design estético e minimalista
9. Ajudar a reconhecer, diagnosticar e corrigir erros  10. Ajuda e documentação.

## Como pontuar

Para cada tela ou tarefa, dê nota **0 / 1 / 2** em cada critério e anote a evidência:

| Tela / tarefa | Evidente | Escaneável | Esforço | Erro e recuperação | Consistência | Observação |
|---|---|---|---|---|---|---|

- **Evidente**: dá para saber o que fazer sem pensar?
- **Escaneável**: o olho acha o principal em 5 segundos?
- **Esforço**: passos, campos e leitura necessários são os mínimos?
- **Erro e recuperação**: errar é fácil de perceber e de desfazer?
- **Consistência**: parece e age como o resto do produto?

Qualquer **0** vira furo. Um **1** em tarefa principal vira furo de severidade Médio.

## Roteiro de teste com 3 pessoas

1. **Abertura (1 min):** "Estamos testando o site, não você. Pense em voz alta."
2. **Primeira impressão (1 min):** mostre a página inicial por 5 segundos e pergunte
   o que é e o que dá para fazer ali.
3. **Tarefas (3 a 5, 10 a 15 min):** objetivos reais, sem dizer onde clicar
   (ex.: "publique um poema", "encontre autores que você segue", "apague sua conta").
4. **Perguntas finais (2 min):** o que foi confuso, o que faltou, o que você mudaria.
5. **Anote:** onde hesitou, onde clicou errado, o que disse em voz alta, o tempo.
6. **Priorize:** o problema que apareceu em 2 ou 3 pessoas e bloqueia a tarefa
   principal vem primeiro; corrija com a menor mudança possível e teste de novo.

## Formato do achado de UX

```
F-014 [Alto] Formulário de cadastro com 11 campos
Tela: /cadastro (app/Views/auth/register.php)
Evidência: 11 campos, 6 sem label visível; botão "Enviar"
Princípio: escolhas sem esforço; boa vontade (dado desnecessário)
Correção mínima: pedir só nome de usuário, e-mail e senha; resto no perfil depois;
botão "Criar minha conta"
```
