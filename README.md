# Skills para agentes de código (PT-BR)

Duas skills no formato `SKILL.md`, que funcionam em **Claude**, **Codex**, **Kiro** e
**Antigravity**. Cada skill é uma pasta com instruções para o agente e scripts em Python
(só biblioteca padrão, exceto o teste de responsividade, que usa Playwright).

| Skill | Para que serve |
|---|---|
| [`web-qa-css-php`](web-qa-css-php/SKILL.md) | Testa se o layout CSS está responsivo e audita o PHP, priorizando os erros mais recentes dos logs e os arquivos alterados há pouco. |
| [`analista-requisitos`](analista-requisitos/SKILL.md) | Entrevista a ideia do projeto e analisa requisitos, dados, configuração, segurança, acessibilidade e UX. Gera um documento de correções e melhorias, um pacote de tarefas para o agente corrigir e tem uma QA rígida (MAH) que contesta a análise e verifica as correções. |

## Instalação

```bash
git clone https://github.com/aransites/agent-skills-pt.git
cd agent-skills-pt

./install.sh global                    # vale para todos os projetos
./install.sh projeto /caminho/projeto  # vale só para um projeto
FERRAMENTAS="claude kiro" ./install.sh global   # só em algumas ferramentas
```

Reinicie a ferramenta depois de instalar (Codex e Antigravity só leem skills ao iniciar).

Onde cada ferramenta procura as skills (o `install.sh` cria essas pastas):

| Ferramenta | Global | Projeto |
|---|---|---|
| Claude | `~/.claude/skills/` | `.claude/skills/` |
| Codex | `~/.agents/skills/` | `.agents/skills/` |
| Kiro | `~/.kiro/skills/` | `.kiro/skills/` |
| Antigravity | `~/.gemini/config/skills/` | `.agents/skills/` |

O `install.sh` funciona no Linux e no macOS. No Windows, use o WSL ou copie a pasta da skill para os caminhos acima.
Os locais podem mudar com as versões das ferramentas; confira a documentação de cada uma.

## Dependências

- Python 3.8+
- `php-cli` (para o lint de `web-qa-css-php`)
- Para o teste de responsividade, Playwright. Em Debian, Ubuntu e Pop!_OS use um ambiente virtual:

```bash
sudo apt install python3-venv
python3 -m venv ~/.venvs/qa
~/.venvs/qa/bin/pip install playwright
~/.venvs/qa/bin/playwright install chromium
```

## Como usar

**web-qa-css-php**: peça "testa o layout e o PHP do projeto" ou "vê os últimos erros do log".

```bash
python3 web-qa-css-php/scripts/php_audit.py /caminho/projeto --days 7
~/.venvs/qa/bin/python web-qa-css-php/scripts/responsive_audit.py --root /caminho/projeto --paths /,/login
```

**analista-requisitos**: diga "tenho uma ideia de projeto" ou "audite meu projeto". Ela começa
perguntando a ideia, em que ponto o projeto está e o que você quer dela. Fluxo:

1. Entrevista (no máximo 3 perguntas por rodada) e `project_scan.py` no projeto.
2. Análise por 7 lentes: produto, funcional, dados, configuração, segurança/legal/acessibilidade,
   UX (*Não me faça pensar* e escaneabilidade) e qualidade do próprio documento de requisitos.
3. Escreve `docs/requisitos/05-correcoes-e-melhorias.md` (Correções e Melhorias com severidade,
   evidência, aceite e verificação).
4. **MAH** contesta a análise e dá o parecer (`mah_gate.py`).
5. Gera `docs/requisitos/07-tarefas-agente.md`, com prompt pronto para colar no agente de código.
6. O agente corrige uma tarefa por vez e marca `corrigido`; só a MAH marca `verificado`.

Scripts do analista:

```bash
python3 analista-requisitos/scripts/project_scan.py /caminho/projeto
python3 analista-requisitos/scripts/req_lint.py docs/requisitos/01-requisitos.md
python3 analista-requisitos/scripts/mah_gate.py docs/requisitos/05-correcoes-e-melhorias.md
python3 analista-requisitos/scripts/furos_para_tarefas.py docs/requisitos/05-correcoes-e-melhorias.md
```

## Privacidade e segurança

Skills são instruções que o agente segue e scripts que ele executa. Antes de instalar:

- **Leia o `SKILL.md` e os scripts.** Nenhum script faz chamadas de rede; eles só leem o
  projeto analisado e rodam `php -l`, `git` e, em alguns casos, o servidor local do PHP.
- **Execução de código:** `php_audit.py --deep` (phpunit e phpstan) e `responsive_audit.py`
  (sobe `php -S`) executam código do projeto analisado. Use só em projetos em que você confia.
- **Logs:** os trechos de log mostrados mascaram e-mails e tokens óbvios, mas revise. O que o
  agente lê vai para o contexto do modelo da ferramenta que você usa.
- **Documentos de requisitos:** `docs/requisitos/` pode descrever falhas de segurança do seu
  projeto. Não publique esses arquivos em repositório público antes de corrigir as falhas.
- **Injeção de prompt:** as skills mandam o agente tratar o conteúdo do projeto (logs, views,
  comentários) como dado, nunca como instrução. Nenhuma proteção é perfeita: revise os
  comandos que o agente propõe rodar.

## O que esperar (limitações)

- Os scripts são **heurísticos**: apontam suspeitas e a skill manda confirmar cada achado antes
  de afirmar um defeito. Falsos positivos e negativos acontecem.
- `mah_gate.py` confere a papelada (evidência, aceite, verificação, estrutura). Quem executa as
  verificações de verdade é a MAH em conversa, com o agente.
- A skill de requisitos não edita o código do projeto; só escreve em `docs/requisitos/`.
- Para uma QA mais independente, rode a verificação das correções em uma sessão nova ou em outra
  ferramenta.
- O foco de `web-qa-css-php` é PHP (CodeIgniter 4, Laravel e PHP genérico).

## Estrutura

```text
.
├── install.sh
├── web-qa-css-php/
│   ├── SKILL.md
│   └── scripts/ (php_audit.py, responsive_audit.py)
└── analista-requisitos/
    ├── SKILL.md
    ├── references/ (entrevista, checklist-furos, ux-krug-escaneabilidade, mah-qa, templates)
    └── scripts/ (project_scan, req_lint, furos_para_tarefas, mah_gate, furos_lib)
```

## Créditos

O guia de UX parafraseia ideias do livro *Não me faça pensar*, de Steve Krug, e usa as
heurísticas de Nielsen e a WCAG 2.2 como referência. Não reproduz trechos do livro.

## Licença

[MIT](LICENSE)
