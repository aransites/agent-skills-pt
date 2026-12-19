"""Leitor do documento de correções e melhorias (itens F-001, F-002...).
Usado por furos_para_tarefas.py e mah_gate.py. Só biblioteca padrão.

Regras do leitor:
- Cada campo aparece UMA vez por item. Campo repetido é registrado em it["dups"]
  (vale o primeiro valor) e o portão da MAH reprova o documento.
- Valor que é só um texto entre parênteses, como "(agente cola aqui)", é placeholder
  e conta como vazio.
"""
import re
import unicodedata

ID_RX = re.compile(r"^(#{2,4})\s+(F-\d+)\s*(?:[—–:\-]\s*(.*))?$")
ANY_HEAD = re.compile(r"^(#{1,6})\s")
FIELD_RX = re.compile(r"^\s*[-*]\s*\*\*\s*([^*:]+?)\s*:?\s*\*\*\s*:?\s*(.*)$")
PLACEHOLDER = re.compile(r"^\(.*\)$", re.S)
DUP = "\0dup"
SEV_ORDER = {"bloqueante": 0, "alto": 1, "medio": 2, "baixo": 3}
SEV_NOME = {"bloqueante": "Bloqueante", "alto": "Alto", "medio": "Médio", "baixo": "Baixo"}
EFF_ORDER = {"p": 0, "m": 1, "g": 2}
STATUS = ("aberto", "em andamento", "corrigido", "verificado", "descartado")
EMPTY = {"", "-", "—", "–", "nenhuma", "nenhum", "n/a", "na", "nao", "não"}


def norm(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn").strip()


def parse_items(text):
    items, cur, last = [], None, None
    for i, line in enumerate(text.splitlines(), 1):
        m = ID_RX.match(line)
        if m:
            if cur:
                items.append(cur)
            cur = {"id": m.group(2), "title": (m.group(3) or "").strip(), "line": i,
                   "level": len(m.group(1)), "f": {}, "dups": []}
            last = None
            continue
        h = ANY_HEAD.match(line)
        if cur and h and len(h.group(1)) <= cur["level"]:
            items.append(cur)
            cur, last = None, None
        if cur:
            fm = FIELD_RX.match(line)
            if fm:
                key = norm(fm.group(1))
                if key in cur["f"]:
                    cur["dups"].append(key)
                    last = DUP
                else:
                    last = key
                    cur["f"][key] = fm.group(2).strip()
            elif last and last != DUP and line.strip():
                cur["f"][last] = (cur["f"][last] + "\n" + line.rstrip()).strip()
    if cur:
        items.append(cur)
    for it in items:
        finalize(it)
    return items


def get(it, key):
    """Valor do campo; placeholder entre parênteses conta como vazio."""
    v = it["f"].get(key, "").strip()
    return "" if PLACEHOLDER.match(v) else v


def finalize(it):
    it["tem_tipo"] = bool(get(it, "tipo"))
    it["tipo"] = "melhoria" if norm(get(it, "tipo")).startswith("melhor") else "correcao"
    sv = norm(get(it, "severidade"))
    it["sev"] = next((k for k in SEV_ORDER if sv.startswith(k[:3])), None)
    st = norm(get(it, "status"))
    it["status"] = next((s for s in STATUS if st.startswith(s)), "aberto")
    ef = norm(get(it, "esforco"))[:1]
    it["esforco"] = ef if ef in EFF_ORDER else "m"
    it["executor"] = "dono" if norm(get(it, "executor")).startswith("dono") else "agente"
    it["deps"] = re.findall(r"F-\d+", get(it, "depende de"))
    dec = get(it, "decisao do dono")
    it["decisao"] = dec
    it["decisao_pendente"] = norm(dec) not in EMPTY and not norm(dec).startswith(("resolvid", "decidid"))


def sort_key(it):
    return (SEV_ORDER.get(it["sev"], 9), EFF_ORDER.get(it["esforco"], 1), int(it["id"][2:]))


def order_items(items):
    """Ordena por severidade e esforço respeitando dependências. Devolve (ordem, ciclo)."""
    ids = {i["id"] for i in items}
    done, order, pending = set(), [], list(items)
    while pending:
        ready = [i for i in pending if all(d in done or d not in ids for d in i["deps"])]
        if not ready:
            return order, pending
        best = min(ready, key=sort_key)
        order.append(best)
        done.add(best["id"])
        pending.remove(best)
    return order, []
