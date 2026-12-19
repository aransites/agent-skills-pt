#!/usr/bin/env python3
"""Transforma o documento de correções e melhorias em um pacote de tarefas para agente
de código (Kiro, Claude, Codex, Antigravity). Só biblioteca padrão.

Uso:
  python3 furos_para_tarefas.py [docs/requisitos/05-correcoes-e-melhorias.md]
         [-o docs/requisitos/07-tarefas-agente.md] [--incluir-melhorias]
         [--modo um-por-vez|lote]

Itens com "Executor: dono" não vão para o agente: aparecem em "Tarefas do dono".
"""
import argparse
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from furos_lib import SEV_NOME, get, order_items, parse_items  # noqa: E402

DEFAULT_IN = "docs/requisitos/05-correcoes-e-melhorias.md"
REQUIRED = [("correcao", "Correção"), ("aceite", "Aceite"), ("verificacao", "Verificação"),
            ("onde", "Onde")]


def indent(text):
    return "\n".join("  " + l if l.strip() else l for l in text.splitlines())


def missing(it):
    return [nome for key, nome in REQUIRED if not get(it, key)]


def render_task(n, it, doc_rel, modo):
    deps = ", ".join(it["deps"]) or "nenhuma"
    out = [f"## Tarefa {n}: {it['id']} · {it['title']}", "",
           f"**Severidade:** {SEV_NOME.get(it['sev'], '?')} · **Tipo:** "
           f"{'Melhoria' if it['tipo'] == 'melhoria' else 'Correção'} · "
           f"**Esforço:** {it['esforco'].upper()} · **Depende de:** {deps}", "",
           "**Contexto**",
           f"- Onde: {get(it, 'onde')}"]
    for key, nome in (("evidencia", "Evidência"), ("impacto", "Impacto")):
        if get(it, key):
            out.append(f"- {nome}: {get(it, key)}")
    fim = ("4. **Pare** e avise que terminou." if modo == "um-por-vez" else
           "4. Siga para a próxima tarefa, **exceto** se a próxima for Bloqueante/Alto, mexer em "
           "banco ou apagar dados: nesses casos pare e peça revisão.")
    out += ["", "**Fazer**", indent(get(it, "correcao")), "",
            "**Não fazer**",
            "- Não alterar nada fora do que este item exige (sem refatoração oportunista).",
            "- Não apagar dados, nem editar migrations já aplicadas; crie uma nova.",
            "- Não esconder o sintoma (por exemplo, `overflow:hidden`, `try/catch` vazio, teste desativado).",
            "", "**Aceite**", indent(get(it, "aceite")), "",
            "**Verificar**", indent(get(it, "verificacao")), "",
            "**Ao terminar**",
            f"1. Cole a saída real da verificação em *Evidência da correção* do {it['id']} em `{doc_rel}` "
            "(troque o texto-padrão entre parênteses; ele conta como vazio).",
            f"2. Mude o Status do {it['id']} para `corrigido` (nunca para `verificado`: isso é da MAH).",
            "3. Atualize `docs/STATUS.md` e `CHANGELOG.md` se o projeto os usa.", fim,
            "", "**Prompt para colar no agente**", "```text",
            f"Leia o AGENTS.md e as regras deste arquivo. Execute SOMENTE a tarefa {it['id']} "
            f"({it['title']}). Siga Fazer e Não fazer, rode a Verificação, cole a saída como "
            f"Evidência da correção no {it['id']} de {doc_rel}, mude o Status para corrigido e pare "
            "para eu revisar. Não execute outras tarefas.", "```", "", "---", ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada", nargs="?", default=DEFAULT_IN)
    ap.add_argument("-o", "--saida")
    ap.add_argument("--incluir-melhorias", action="store_true")
    ap.add_argument("--modo", choices=["um-por-vez", "lote"], default="um-por-vez")
    a = ap.parse_args()
    src = Path(a.entrada)
    if not src.is_file():
        sys.exit(f"Arquivo não encontrado: {src}")
    items = parse_items(src.read_text("utf-8", "replace"))
    if not items:
        sys.exit("Nenhum item F-### encontrado (ver templates.md, seção 6).")
    dst = Path(a.saida) if a.saida else src.with_name("07-tarefas-agente.md")
    doc_rel = a.entrada

    avisos = [f"{i['id']}: campo repetido ({', '.join(sorted(set(i['dups'])))}); usei o primeiro "
              "valor. Corrija o documento." for i in items if i["dups"]]
    todo = [i for i in items if i["status"] in ("aberto", "em andamento")
            and (a.incluir_melhorias or i["tipo"] == "correcao")]
    skipped = len(items) - len(todo)
    dono = [i for i in todo if i["executor"] == "dono"]
    agente = [i for i in todo if i["executor"] != "dono"]
    waiting = [i for i in agente if i["decisao_pendente"]]
    incomplete = [i for i in agente if not i["decisao_pendente"] and (missing(i) or not i["sev"])]
    ready_items = [i for i in agente if i not in waiting and i not in incomplete]
    ordem, ciclo = order_items(ready_items)
    blocked_ids = {i["id"] for i in waiting + incomplete + dono}
    exec_list = [i for i in ordem if not any(d in blocked_ids for d in i["deps"])]
    held = [i for i in ordem if i not in exec_list]

    L = [f"# Tarefas para o agente de código ({date.today():%d/%m/%Y})", "",
         f"Origem: `{doc_rel}` · Modo: **{a.modo}** · Executáveis: {len(exec_list)}", ""]
    if avisos:
        L += ["## Avisos do documento (corrija antes de confiar neste pacote)", ""]
        L += [f"- {x}" for x in avisos] + [""]
    L += ["## Regras (valem para todas as tarefas)", "",
          "1. Leia `AGENTS.md`, `docs/STATUS.md` e `docs/DECISIONS.md` antes de começar.",
          "2. Execute **uma tarefa por vez**, na ordem abaixo, e só o que ela pede."
          if a.modo == "um-por-vez" else
          "2. Execute na ordem abaixo. Pare antes de qualquer item Bloqueante ou Alto, de mudança de banco e de apagar dados.",
          "3. Rode a **Verificação** da tarefa e cole a saída **real**. Sem saída colada, não vale.",
          "4. O agente marca `corrigido`. Só a QA **MAH** marca `verificado`.",
          "5. Dúvida de negócio: pare e pergunte; não decida sozinho.",
          "6. Respeite as regras do projeto (segurança, self-hosted, CSP, testes passando sem warnings).",
          "", "---", ""]
    if not exec_list:
        L += ["_Nenhuma tarefa executável no momento (veja as seções abaixo)._", ""]
    for n, it in enumerate(exec_list, 1):
        L.append(render_task(n, it, doc_rel, a.modo))
    if held:
        L += ["## Seguradas por dependência", ""]
        L += [f"- {i['id']} · {i['title']} (depende de {', '.join(i['deps'])})" for i in held] + [""]
    if dono:
        L += ["## Tarefas do dono (não vão para o agente)", ""]
        for i in dono:
            L.append(f"- {i['id']} · {i['title']}")
            if get(i, "aceite"):
                L.append(f"  - Aceite: {get(i, 'aceite').splitlines()[0]}")
            if get(i, "verificacao"):
                L.append(f"  - Como registrar: {get(i, 'verificacao').splitlines()[0]}")
        L.append("")
    if waiting:
        L += ["## Aguardando decisão do dono (não executar)", ""]
        L += [f"- {i['id']} · {i['title']}: {i['decisao'].splitlines()[0]}" for i in waiting] + [""]
    if incomplete:
        L += ["## Incompletas (a MAH não aceita tarefa sem isto; complete o documento)", ""]
        for i in incomplete:
            falta = missing(i) + ([] if i["sev"] else ["Severidade"])
            L.append(f"- {i['id']} · {i['title']}: falta {', '.join(falta)}")
        L.append("")
    if ciclo:
        L += ["## Ciclo de dependências (corrija o campo Depende de)", ""]
        L += [f"- {i['id']} · {i['title']}" for i in ciclo] + [""]
    L.append(f"_Itens ignorados (já corrigidos, verificados, descartados ou melhorias): {skipped}._")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("\n".join(L) + "\n", "utf-8")
    print(f"Gerado: {dst}")
    print(f"- executáveis: {len(exec_list)} | do dono: {len(dono)} | aguardando decisão: "
          f"{len(waiting)} | incompletas: {len(incomplete)} | seguradas: {len(held)} | "
          f"ciclo: {len(ciclo)} | avisos: {len(avisos)}")
    for x in avisos:
        print(f"AVISO {x}")


if __name__ == "__main__":
    main()
