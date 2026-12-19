#!/usr/bin/env bash
# Instala as skills deste repositório no Claude, Codex, Kiro e Antigravity.
# Compatível com bash 3.2 (macOS) e bash 4+ (Linux). No Windows, use WSL ou copie as pastas.
#
#   ./install.sh global                   -> vale para todos os projetos
#   ./install.sh projeto /caminho/projeto -> vale só para aquele projeto
#
# Opcional: limitar as ferramentas
#   FERRAMENTAS="claude kiro" ./install.sh global
set -eu

AQUI="$(cd "$(dirname "$0")" && pwd)"
MODO="${1:-}"
PROJ="${2:-}"
FERRAMENTAS="${FERRAMENTAS:-claude codex kiro antigravity}"

uso() { echo "Uso: $0 global | $0 projeto /caminho/do/projeto"; exit 1; }

case "$MODO" in
  global) ;;
  projeto) [ -d "$PROJ" ] || uso; PROJ="$(cd "$PROJ" && pwd)" ;;
  *) uso ;;
esac

destino() {  # $1 = ferramenta
  case "$MODO:$1" in
    global:claude)       echo "$HOME/.claude/skills" ;;
    global:codex)        echo "$HOME/.agents/skills" ;;
    global:kiro)         echo "$HOME/.kiro/skills" ;;
    global:antigravity)  echo "$HOME/.gemini/config/skills" ;;
    projeto:claude)      echo "$PROJ/.claude/skills" ;;
    projeto:codex)       echo "$PROJ/.agents/skills" ;;
    projeto:kiro)        echo "$PROJ/.kiro/skills" ;;
    projeto:antigravity) echo "$PROJ/.agents/skills" ;;  # o Antigravity também lê .agents/skills
    *) echo "" ;;
  esac
}

achou=0
for skill in "$AQUI"/*/; do
  [ -f "${skill}SKILL.md" ] || continue
  achou=1
  nome="$(basename "$skill")"
  feitos=""
  for f in $FERRAMENTAS; do
    dir="$(destino "$f")"
    if [ -z "$dir" ]; then echo "Ferramenta desconhecida: $f"; continue; fi
    case " $feitos " in *" $dir "*) echo "= $nome ($f): já instalado em $dir"; continue ;; esac
    mkdir -p "$dir"
    [ -n "$nome" ] && rm -rf "${dir:?}/$nome"
    cp -R "$skill" "$dir/$nome"
    chmod +x "$dir/$nome"/scripts/*.py 2>/dev/null || true
    feitos="$feitos $dir"
    echo "✔ $nome ($f): $dir/$nome"
  done
done
[ "$achou" = 1 ] || { echo "Nenhuma skill (pasta com SKILL.md) encontrada em $AQUI"; exit 1; }

echo
echo "Reinicie as ferramentas (Codex e Antigravity só leem skills ao iniciar)."
