#!/usr/bin/env python3
"""Portão MAH: veredito rígido sobre o documento de correções e melhorias.
Confere a papelada (evidência, aceite, verificação, onde, dependências, status, estrutura,
classificação e achados da MAH). A verificação real das correções é feita pela MAH
executando as checagens.

Códigos de saída: 0 APROVADO · 2 APROVADO COM RESSALVAS · 1 REPROVADO
Uso: python3 mah_gate.py [docs/requisitos/05-correcoes-e-melhorias.md]
                         [--parecer docs/requisitos/06-parecer-mah.md] [--json]
"""
import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from furos_lib import SEV_NOME, get, order_items, parse_items  # noqa: E402

DEFAULT_IN = "docs/requisitos/05-correcoes-e-melhorias.md"
NAO_VERIFICADO = ("aberto", "em andamento", "corrigido")
VAGUE_EVID = re.compile(r"\b(parece|provavelmente|deve funcionar|acho que|talvez)\b", re.I)
SMELL = re.compile(r"inutiliz\w*|quebrad\w*|impede\w*|n[aã]o funciona\w*|perda de dados|"
                   r"vazamento|sem playback|ileg[ií]vel|n[aã]o toca", re.I)
REQ = (("evidencia", "Evidência"), ("aceite", "Aceite"), ("verificacao", "Verificação"),
       ("correcao", "Correção"), ("onde", "Onde"))


def norm_ok(text):
    return text.lower().strip().startswith(("aprovad", "ok"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada", nargs="?", default=DEFAULT_IN)
    ap.add_argument("--parecer")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    src = Path(a.entrada)
    if not src.is_file():
        sys.exit(f"Arquivo não encontrado: {src}")
    text = src.read_text("utf-8", "replace")
    items = parse_items(text)
    rep, warn, rules = [], [], []

    def rule(code, nome, falhas, grave=True):
        rules.append({"regra": code, "nome": nome, "ok": not falhas, "detalhes": falhas})
        (rep if grave else warn).extend(f"{code}: {f}" for f in falhas)

    if not items:
        print("# Parecer MAH\n\n**Veredito: REPROVADO**\n\n- Nenhum item F-### encontrado no documento.")
        sys.exit(1)

    vivos = [i for i in items if i["status"] != "descartado"]
    corr = [i for i in vivos if i["tipo"] == "correcao"]
    ids = [i["id"] for i in items]
    dup = [k for k, n in Counter(ids).items() if n > 1]
    orphan = [f"{i['id']} depende de {d}" for i in items for d in i["deps"] if d not in ids]
    _, ciclo = order_items(vivos)

    def abertos(sev):
        return [i for i in corr if i["sev"] == sev and i["status"] in NAO_VERIFICADO]

    rule("R1", "Nenhum Bloqueante sem verificação",
         [f"{i['id']} ({i['status']}) {i['title']}" for i in abertos("bloqueante")])
    rule("R2", "Nenhum Alto sem verificação",
         [f"{i['id']} ({i['status']}) {i['title']}" for i in abertos("alto")])
    r3 = [f"{i['id']} sem severidade válida" for i in items if not i["sev"]]
    r3 += [f"{i['id']} sem campo Tipo (Correção ou Melhoria)" for i in items if not i["tem_tipo"]]
    r3 += [f"{i['id']}: melhoria não pode ser Bloqueante/Alto (reclassifique como Correção)"
           for i in items if i["tipo"] == "melhoria" and i["sev"] in ("bloqueante", "alto")]
    rule("R3", "Severidade e tipo coerentes", r3)
    smell = []
    for i in vivos:
        baixo = i["tipo"] == "melhoria" or i["sev"] == "baixo"
        m = SMELL.search(get(i, "impacto")) if baixo else None
        if m:
            rot = "Melhoria" if i["tipo"] == "melhoria" else "Baixo"
            smell.append(f"{i['id']} ({rot}): o impacto diz '{m.group(0)}'; reavalie tipo e "
                         "severidade pela régua da MAH")
    rule("R3b", "Classificação coerente com o impacto descrito", smell, grave=False)
    inval = []
    for i in vivos:
        faltam = [n for k, n in REQ if not get(i, k)]
        if faltam:
            inval.append((i, f"{i['id']} sem {', '.join(faltam)}"))
        elif VAGUE_EVID.search(get(i, "evidencia")):
            inval.append((i, f"{i['id']}: evidência com linguagem de suposição (parece, provavelmente)"))
    grave_ids = {i["id"] for i in corr if i["sev"] in ("bloqueante", "alto")}
    rule("R4", "Item Bloqueante/Alto completo (evidência, aceite, verificação, correção, onde)",
         [m for i, m in inval if i["id"] in grave_ids])
    rule("R4b", "Demais itens completos", [m for i, m in inval if i["id"] not in grave_ids],
         grave=False)
    sem_prova = []
    for i in items:
        if i["status"] in ("corrigido", "verificado") and not get(i, "evidencia da correcao"):
            sem_prova.append(f"{i['id']} marcado {i['status']} sem Evidência da correção "
                             "(texto-padrão entre parênteses conta como vazio)")
        if i["status"] == "verificado" and not norm_ok(get(i, "verificacao mah")):
            sem_prova.append(f"{i['id']} marcado verificado sem 'Verificação MAH: aprovada'")
    rule("R5", "Correção sem prova não conta", sem_prova)
    r6 = [f"ID duplicado {d}" for d in dup] + orphan + [f"ciclo envolvendo {i['id']}" for i in ciclo]
    r6 += [f"{i['id']}: campo repetido ({', '.join(sorted(set(i['dups'])))}); cada campo aparece uma vez"
           for i in items if i["dups"]]
    rule("R6", "Estrutura íntegra (IDs únicos, dependências, sem campo repetido)", r6)
    menores = [f"{i['id']} ({SEV_NOME.get(i['sev'], '?')}, {i['status']}) {i['title']}"
               for i in corr if i["sev"] in ("medio", "baixo") and i["status"] in NAO_VERIFICADO]
    rule("R7", "Médio e Baixo tratados ou aceitos pelo dono", menores, grave=False)
    pend = [f"{i['id']} aguarda decisão: {i['decisao'].splitlines()[0][:80]}"
            for i in items if i["decisao_pendente"] and i["status"] in NAO_VERIFICADO]
    rule("R8", "Sem decisão do dono pendente", pend, grave=False)
    pp = Path(a.parecer) if a.parecer else src.with_name("06-parecer-mah.md")
    if pp.is_file():
        mah_ids = sorted(set(re.findall(r"MAH-\d{3}", pp.read_text("utf-8", "replace"))))
        rule("R9", "Achados novos da MAH registrados como F-### no documento",
             [f"{m} está no parecer e não no documento (o agente nunca vai vê-lo)"
              for m in mah_ids if m not in text])

    aguard = [i for i in corr if i["status"] == "corrigido" and get(i, "evidencia da correcao")]
    dono = [i for i in vivos if i["executor"] == "dono" and i["status"] in NAO_VERIFICADO]
    verdict = "REPROVADO" if rep else "APROVADO COM RESSALVAS" if warn else "APROVADO"
    code = 1 if rep else 2 if warn else 0
    cont = Counter(i["tipo"] for i in items)

    if a.json:
        print(json.dumps({"veredito": verdict, "regras": rules,
                          "aguardando_verificacao": [i["id"] for i in aguard],
                          "tarefas_do_dono": [i["id"] for i in dono]}, ensure_ascii=False, indent=2))
        sys.exit(code)
    print(f"# Parecer MAH — {src.name}\n\n**Veredito: {verdict}**\n")
    print(f"Itens: {len(items)} · Correções: {cont['correcao']} · Melhorias: {cont['melhoria']}\n")
    print("| Regra | Critério | Resultado |\n|---|---|---|")
    for r in rules:
        res = "ok" if r["ok"] else f"FALHOU ({len(r['detalhes'])})"
        print(f"| {r['regra']} | {r['nome']} | {res} |")
    for titulo, lista in (("Motivos da reprovação", rep), ("Ressalvas", warn)):
        if lista:
            print(f"\n## {titulo}")
            for m in lista:
                print(f"- {m}")
    if aguard:
        print("\n## Corrigidos aguardando a verificação da MAH (executar a Verificação de cada um)")
        for i in aguard:
            print(f"- {i['id']} · {i['title']}")
    if dono:
        print("\n## Tarefas do dono em aberto")
        for i in dono:
            print(f"- {i['id']} · {i['title']}")
    print("\nEste portão confere documentação e prova. Ele não substitui executar as verificações.")
    sys.exit(code)


if __name__ == "__main__":
    main()
