#!/usr/bin/env python3
"""Lint de documento de requisitos em Markdown (formato de references/templates.md).

Checa: falta de prioridade/descrição/critério de aceite, IDs duplicados, palavras vagas
sem métrica, requisitos compostos, referências órfãs, solução disfarçada de requisito.
Só biblioteca padrão.  Uso: python3 req_lint.py arquivo.md [--json]"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ID_RX = r"[A-Z]{2,4}-\d+"
HEAD_RX = re.compile(r"^(#{1,6})\s+(" + ID_RX + r")\b\s*(?:[—–:\-]\s*(.*))?$")
ANY_HEAD = re.compile(r"^(#{1,6})\s")
FIELD_RX = re.compile(r"^\s*[-*]\s*\*\*\s*([^*:]+?)\s*:?\s*\*\*\s*:?\s*(.*)$")
PRIORITY_RX = re.compile(r"\b(must|should|could|won'?t|essencial|alta|m[eé]dia|baixa|p[0-3])\b", re.I)
GHERKIN_RX = re.compile(r"\b(dado|quando|ent[aã]o|given|when|then)\b", re.I)
DEVE_RX = re.compile(r"\b(deve|dever[aá]|devem|shall|must)\b", re.I)
VAGUE = ["rápido", "rápida", "rapidamente", "fácil", "facilmente", "simples", "intuitivo",
         "intuitiva", "amigável", "moderno", "moderna", "bonito", "bonita", "robusto", "robusta",
         "flexível", "escalável", "seguro", "segura", "eficiente", "adequado", "adequada",
         "apropriado", "razoável", "otimizado", "otimizada", "melhor", "boa performance",
         "e assim por diante", "entre outros", "etc", "se necessário", "quando possível",
         "sempre", "nunca", "todos os", "qualquer", "user-friendly", "fast", "easy", "robust",
         "as needed", "if possible"]
COMPOUND = ["e também", "bem como", "além de", "e/ou", "assim como", "and also", "as well as"]
TECH = ["mysql", "postgres", "redis", "react", "vue", "angular", "laravel", "codeigniter",
        "docker", "graphql", "jquery", "bootstrap", "tailwind", "mongodb", "firebase", "aws"]
SEV_ORDER = {"alto": 0, "medio": 1, "baixo": 2}


def parse_blocks(lines):
    blocks, cur = [], None
    for i, line in enumerate(lines, 1):
        m = HEAD_RX.match(line)
        if m:
            if cur:
                blocks.append(cur)
            cur = {"level": len(m.group(1)), "id": m.group(2), "title": (m.group(3) or "").strip(),
                   "line": i, "fields": {}, "body": []}
            continue
        h = ANY_HEAD.match(line)
        if cur and h and len(h.group(1)) <= cur["level"]:
            blocks.append(cur)
            cur = None
        if cur:
            cur["body"].append(line)
            fm = FIELD_RX.match(line)
            if fm:
                cur["_last"] = fm.group(1).strip().lower()
                cur["fields"][cur["_last"]] = fm.group(2).strip()
            elif cur.get("_last") and line.strip():
                cur["fields"][cur["_last"]] += " " + line.strip()
    if cur:
        blocks.append(cur)
    return blocks


def field(b, *names):
    for k, v in b["fields"].items():
        if any(k.startswith(n) for n in names):
            return v
    return None


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+|\n", text) if s.strip()]


def has_metric(s):
    return bool(re.search(r"\d", s))


def lint(path):
    text = path.read_text("utf-8", "replace")
    lines = text.splitlines()
    blocks = parse_blocks(lines)
    issues = []

    def add(sev, rid, line, msg):
        issues.append({"sev": sev, "id": rid, "line": line, "msg": msg})

    ids = [b["id"] for b in blocks]
    known = set(ids)
    for rid, n in Counter(ids).items():
        if n > 1:
            add("alto", rid, 0, f"ID duplicado ({n} vezes)")
    stats = Counter(b["id"].split("-")[0] for b in blocks)
    with_accept = 0
    prios = Counter()

    for b in blocks:
        rid, ln = b["id"], b["line"]
        kind = rid.split("-")[0]
        desc = field(b, "descri") or ""
        prio = field(b, "prioridade")
        acc = field(b, "aceite", "crit")
        if not desc:
            add("alto", rid, ln, "sem **Descrição**")
        elif kind in ("RF", "RN", "RNF") and not DEVE_RX.search(desc):
            add("baixo", rid, ln, "descrição sem 'deve' (use: O sistema deve …)")
        if not prio:
            add("medio", rid, ln, "sem **Prioridade** (Must, Should, Could, Won't)")
        else:
            m = PRIORITY_RX.search(prio)
            if m:
                prios[m.group(1).capitalize()] += 1
            else:
                add("medio", rid, ln, f"prioridade inválida: '{prio[:20]}'")
        if kind != "RC":
            if not acc or len(acc) < 10:
                sev = "alto" if prio and re.search(r"must|essencial|alta|p0|p1", prio, re.I) else "medio"
                add(sev, rid, ln, "sem **Aceite** (critério verificável)")
            else:
                with_accept += 1
                if not GHERKIN_RX.search(acc) and not has_metric(acc):
                    add("baixo", rid, ln, "aceite sem Dado/Quando/Então e sem número verificável")
        body = desc + " " + (acc or "")
        for s in sentences(body):
            low = s.lower()
            hit = [w for w in VAGUE if re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", low)]
            if hit and not has_metric(s):
                add("medio", rid, ln, f"termo vago sem métrica: {', '.join(hit[:3])}")
        if len(DEVE_RX.findall(desc)) > 1 or any(c in desc.lower() for c in COMPOUND):
            add("medio", rid, ln, "possível requisito composto (divida em um comportamento por requisito)")
        if kind == "RF":
            tech = [t for t in TECH if re.search(r"\b" + t + r"\b", desc.lower())]
            if tech:
                add("baixo", rid, ln, f"solução disfarçada de requisito ({', '.join(tech)}); mova para RC")
        for ref_name in ("depende", "origem"):
            val = field(b, ref_name) or ""
            for ref in re.findall(ID_RX, val):
                if ref not in known:
                    add("medio", rid, ln, f"referência órfã: {ref} não existe")

    if not blocks:
        add("alto", "-", 0, "nenhum requisito com ID encontrado (use '### RF-001 — Título'; ver templates.md)")
    else:
        if not any(k == "RNF" for k in stats):
            add("medio", "-", 0, "nenhum RNF: faltam desempenho, segurança, acessibilidade, LGPD, disponibilidade")
        for kind in stats:
            nums = sorted(int(b["id"].split("-")[1]) for b in blocks if b["id"].startswith(kind + "-"))
            gaps = [n for n in range(nums[0], nums[-1] + 1) if n not in nums]
            if gaps:
                add("baixo", kind, 0, f"saltos na numeração: {', '.join(f'{kind}-{g:03d}' for g in gaps[:5])}")
    issues.sort(key=lambda x: (SEV_ORDER[x["sev"]], x["id"]))
    return blocks, issues, stats, with_accept, prios


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    p = Path(a.file)
    if not p.is_file():
        sys.exit(f"Arquivo não encontrado: {p}")
    blocks, issues, stats, acc, prios = lint(p)
    if a.json:
        print(json.dumps({"requirements": len(blocks), "issues": issues}, ensure_ascii=False, indent=2))
    else:
        print(f"# Lint de requisitos — {p.name}")
        tipos = ", ".join(f"{k}: {v}" for k, v in sorted(stats.items())) or "nenhum"
        print(f"- Requisitos: {len(blocks)} ({tipos})")
        if blocks:
            print(f"- Com critério de aceite: {acc}/{len([b for b in blocks if not b['id'].startswith('RC-')])}")
            print(f"- Prioridades: {', '.join(f'{k}: {v}' for k, v in prios.items()) or 'nenhuma'}")
        for sev, title in (("alto", "Alto"), ("medio", "Médio"), ("baixo", "Baixo")):
            rows = [i for i in issues if i["sev"] == sev]
            if rows:
                print(f"\n## {title} ({len(rows)})")
                for i in rows:
                    loc = f" (linha {i['line']})" if i["line"] else ""
                    print(f"- {i['id']}{loc}: {i['msg']}")
        if not issues:
            print("\nNenhum problema encontrado pelas regras automáticas.")
        print("\nSão heurísticas: revise cada apontamento antes de aceitar.")
    sys.exit(1 if any(i["sev"] == "alto" for i in issues) else 0)


if __name__ == "__main__":
    main()
