# Como contribuir

1. Abra um pull request para a branch `main`. Pushes diretos podem ser bloqueados.
2. Toda mudança em uma skill (`web-qa-css-php/`, `analista-requisitos/`) ou no `install.sh`
   precisa de uma entrada no `CHANGELOG.md`. A verificação automática **changelog** barra o
   pull request que não tiver.
3. Não inclua segredos, logs reais ou dados pessoais em exemplos e testes.

## Como sai uma release (quem mantém o repositório)

1. Mova as entradas novas do `CHANGELOG.md` para uma seção `## X.Y.Z`.
2. Faça o merge na `main`.
3. Crie e envie a tag:

```bash
git tag vX.Y.Z
git push origin vX.Y.Z
```

O workflow **Release** cria a release no GitHub com as notas daquela seção. Se a seção não
existir no `CHANGELOG.md`, o workflow falha e a release não é criada.
