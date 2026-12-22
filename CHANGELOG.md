# Changelog

## 0.1.2
- Release automática: o workflow `Release` cria a release ao enviar uma tag `vX.Y.Z`, com as notas do CHANGELOG.
- Verificação `changelog` em pull requests que alteram as skills ou o `install.sh`.
- `CONTRIBUTING.md` e modelo de pull request.

## 0.1.1
- Ambas as skills: regra explícita de que o conteúdo do projeto analisado é dado, não
  instrução (defesa contra injeção de prompt), e de mascarar segredos nas evidências.
- `php_audit.py`: mascara e-mails, tokens e senhas óbvios nos trechos de log.
- `install.sh`: compatível com bash 3.2 (macOS), sem arrays associativos.
- README: seção de privacidade e segurança; avisos sobre execução de código do projeto e
  sobre não publicar `docs/requisitos/` antes de corrigir falhas.

## 0.1.0
- `web-qa-css-php`: auditoria de PHP (lint, logs recentes, git, padrões de risco) e teste de
  responsividade com Playwright (320, 375, 768, 1024 e 1440 px) mais análise estática de CSS.
- `analista-requisitos`: entrevista, requisitos, dados, configuração, UX, documento de
  correções e melhorias, pacote de tarefas para agente de código e a QA rígida MAH
  (portão `mah_gate.py`).
- `install.sh` para Claude, Codex, Kiro e Antigravity.
