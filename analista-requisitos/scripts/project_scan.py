#!/usr/bin/env python3
"""Inventário e checagens estáticas de um projeto web (PHP, Node, Python...).
Só biblioteca padrão. Nunca imprime valores de segredos.

Uso: python3 project_scan.py [RAIZ] [--json] [--max-routes 60]"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

EXCL = {"vendor", "node_modules", ".git", "writable", "storage", "build", "dist", "cache",
        ".venv", "venv", "__pycache__", ".next"}
ORDER = {"alta": 0, "media": 1, "baixa": 2, "info": 3}
F = []


def add(sev, cat, p, line, msg, root=None):
    rel = str(p.relative_to(root)) if (p and root) else "(projeto)"
    F.append({"sev": sev, "cat": cat, "file": rel, "line": line, "msg": msg})


def rd(p, limit=1_000_000):
    try:
        if p.stat().st_size > limit:
            return ""
        return p.read_text("utf-8", "replace")
    except OSError:
        return ""


def iter_files(root, exts):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in EXCL]
        for fn in fns:
            if fn.endswith(exts):
                yield Path(dp) / fn


def lineno(text, pos):
    return text.count("\n", 0, pos) + 1


# ---------- inventário ----------
def detect_stack(root):
    out = []
    cj = root / "composer.json"
    if cj.exists():
        try:
            req = json.loads(rd(cj)).get("require", {})
            name = "CodeIgniter 4" if "codeigniter4/framework" in req else \
                "Laravel" if "laravel/framework" in req else "PHP"
            out.append(f"{name} (composer): " + ", ".join(f"{k} {v}" for k, v in list(req.items())[:7]))
        except ValueError:
            out.append("PHP (composer.json inválido)")
    if (root / "wp-config.php").exists():
        out.append("WordPress")
    pj = root / "package.json"
    if pj.exists():
        try:
            d = json.loads(rd(pj))
            deps = {**d.get("dependencies", {}), **d.get("devDependencies", {})}
            out.append("Node (package.json): " + ", ".join(f"{k} {v}" for k, v in list(deps.items())[:8]))
        except ValueError:
            out.append("Node (package.json inválido)")
    for n in ("requirements.txt", "pyproject.toml"):
        if (root / n).exists():
            out.append(f"Python ({n}): " + ", ".join(rd(root / n).split()[:6]))
    for n in ("go.mod", "Gemfile", "pubspec.yaml"):
        if (root / n).exists():
            out.append(n)
    return out or ["não identificada"]


DOCS = ["README.md", "AGENTS.md", "CLAUDE.md", "CHANGELOG.md", "LICENSE", "docs/ARCHITECTURE.md",
        "docs/DECISIONS.md", "docs/SECURITY.md", "docs/TESTING.md", "docs/STATUS.md",
        "docs/DEPLOY.md", "docs/DATABASE.md"]
ROUTE_RX = [re.compile(r"\$routes->(get|post|put|patch|delete|match|group|resource|presenter|add)\s*\(\s*([^;]{0,90})"),
            re.compile(r"Route::(get|post|put|patch|delete|match|group|resource|apiResource|view)\s*\(\s*([^;]{0,90})")]


def routes(root):
    out = []
    files = [root / "app/Config/Routes.php"] + sorted((root / "routes").glob("*.php")) \
        if (root / "routes").is_dir() else [root / "app/Config/Routes.php"]
    for p in files:
        if not p.exists():
            continue
        for i, line in enumerate(rd(p).splitlines(), 1):
            if line.strip().startswith(("//", "#", "*")):
                continue
            for rx in ROUTE_RX:
                m = rx.search(line)
                if m:
                    arg = re.sub(r"\s+", " ", m.group(2))[:80].rstrip(");, ")
                    out.append(f"{m.group(1).upper()} {arg}  ({p.name}:{i})")
    return out


TBL_RX = re.compile(r"(?:createTable|Schema::create)\(\s*['\"](\w+)['\"]|"
                    r"CREATE TABLE(?: IF NOT EXISTS)?\s+`?(\w+)`?", re.I)


def database(root):
    files = []
    for d in ("app/Database/Migrations", "database/migrations", "migrations"):
        if (root / d).is_dir():
            files += sorted((root / d).glob("*.php"))
    files += list(iter_files(root, (".sql",)))[:20]
    tables, fks, nots = [], 0, []
    for p in files:
        t = rd(p, 3_000_000)
        names = [a or b for a, b in TBL_RX.findall(t)]
        tables += names
        fks += len(re.findall(r"addForeignKey|foreign\(|FOREIGN KEY|constrained\(", t, re.I))
        if names and not re.search(r"created_at|updated_at|timestamps\(", t):
            nots.append((p, names))
    return files, sorted(set(tables)), fks, nots


# ---------- configuração ----------
def env_keys(p, only_active):
    keys = {}
    for line in rd(p).splitlines():
        m = re.match(r"^\s*(#\s*)?([A-Za-z_][\w.]*)\s*=\s*(.*)$", line)
        if m and not (only_active and m.group(1)):
            keys[m.group(2)] = m.group(3).strip().strip("'\"")
    return keys


SECRET_RX = re.compile(r"""\b(api[_-]?key|secret|passw(?:or)?d|token|private[_-]?key)\b\s*(?:=>|=|:)\s*['"]([^'"\s]{8,})['"]""", re.I)
SAFE_LINE = re.compile(r"env\(|getenv|process\.env|\$_ENV|config\(|example|changeme|your_|xxxx|placeholder|\*\*\*", re.I)


def config_checks(root):
    ex = next((root / n for n in (".env.example", "env.example", "env", ".env.dist")
               if (root / n).is_file()), None)
    real = root / ".env"
    flags = {}
    if real.exists():
        rk = env_keys(real, True)
        for k, v in rk.items():
            if re.search(r"ENVIRONMENT|APP_ENV|DEBUG", k, re.I):
                flags[k] = v
        if ex:
            exk = env_keys(ex, False)
            extra = sorted(set(rk) - set(exk))
            if extra:
                add("media", "config", ex, None, f".env tem chaves sem exemplo documentado: {', '.join(extra[:10])}", root)
        else:
            add("media", "config", real, None, "não há .env.example para documentar as variáveis", root)
        gi = rd(root / ".gitignore")
        if (root / ".git").exists() and not re.search(r"^/?\.env\b", gi, re.M):
            add("alta", "config", real, None, ".env existe e não está no .gitignore (risco de vazar segredos)", root)
        for k, v in flags.items():
            if v.lower() in ("development", "local", "true", "1", "dev"):
                add("info", "config", real, None, f"{k} em modo de desenvolvimento neste .env; confirme que produção usa production/debug desligado", root)
    elif not ex:
        add("media", "config", None, None, "nenhum .env nem .env.example: configuração não documentada", root)
    if (root / "composer.json").exists() and not (root / "composer.lock").exists():
        add("media", "config", None, None, "composer.lock ausente (versões não travadas)", root)
    docroot = root / "public" if (root / "public").is_dir() else root
    risky = re.compile(r"\.(sql|zip|tar|gz|bak|old|log|swp)$|^(phpinfo|info|test|adminer|dump)\.php$|^\.env", re.I)
    for dp, dns, fns in os.walk(docroot):
        dns[:] = [d for d in dns if d not in EXCL]
        for fn in fns:
            if risky.search(fn):
                add("alta", "config", Path(dp) / fn, None, "arquivo sensível na pasta pública (backup, dump, log, .env ou phpinfo)", root)
    n_sec = 0
    for p in iter_files(root, (".php", ".js", ".py")):
        if any(x in p.parts for x in ("tests", "test", "Tests")) or p.name.endswith(".min.js"):
            continue
        t = rd(p)
        for m in SECRET_RX.finditer(t):
            line = t.splitlines()[lineno(t, m.start()) - 1]
            if not SAFE_LINE.search(line) and n_sec < 20:
                add("alta", "segredo", p, lineno(t, m.start()), f"possível segredo fixo no código ({m.group(1)}); valor omitido", root)
                n_sec += 1
        if re.search(r"display_errors['\"]?\s*,\s*['\"]?(1|on|true)|error_reporting\(\s*0\s*\)|phpinfo\(\)", t, re.I):
            add("media", "config", p, None, "display_errors ligado, error_reporting(0) ou phpinfo()", root)
    return flags


# ---------- UX e escaneabilidade ----------
TAG = re.compile(r"<[^>]+>")
PHP = re.compile(r"<\?(?:php|=).*?\?>", re.S)
GENERIC = re.compile(r"<a\b[^>]*>\s*(clique aqui|aqui|saiba mais|leia mais|mais|click here|read more|here)\s*</a>", re.I)


def plain(s):
    return re.sub(r"\s+", " ", TAG.sub(" ", PHP.sub(" ", s))).strip()


def view_files(root):
    for p in iter_files(root, (".php", ".html", ".twig", ".ejs")):
        parts = set(p.parts)
        if parts & {"Views", "views", "templates"} or (p.suffix == ".html") or \
                ("public" in parts and p.suffix == ".php" and p.name != "index.php"):
            yield p


def ux_checks(root):
    n = 0
    for p in list(view_files(root))[:400]:
        n += 1
        t = rd(p)
        if re.search(r"lorem ipsum", t, re.I):
            add("media", "ux", p, None, "texto 'Lorem ipsum' esquecido", root)
        for m in re.finditer(r"<p\b[^>]*>(.*?)</p>", t, re.S | re.I):
            words = len(plain(m.group(1)).split())
            if words > 90:
                add("media", "escaneabilidade", p, lineno(t, m.start()), f"parágrafo de {words} palavras (bloco de texto; quebre ou use lista/subtítulo)", root)
        for m in GENERIC.finditer(t):
            add("baixa", "escaneabilidade", p, lineno(t, m.start()), "link com texto genérico ('clique aqui', 'saiba mais'); descreva o destino", root)
        for m in re.finditer(r"<img\b(?![^>]*\balt=)[^>]*>", t, re.I):
            add("media", "a11y", p, lineno(t, m.start()), "imagem sem atributo alt", root)
        for m in re.finditer(r"<button\b([^>]*)>(.*?)</button>", t, re.S | re.I):
            if not plain(m.group(2)) and not re.search(r"aria-label|title=", m.group(1), re.I):
                add("media", "a11y", p, lineno(t, m.start()), "botão sem texto e sem aria-label", root)
        for m in re.finditer(r"<form\b([^>]*)>(.*?)</form>", t, re.S | re.I):
            attrs, block, ln = m.group(1), m.group(2), lineno(t, m.start())
            fields = re.findall(r"<(?:input|select|textarea)\b([^>]*)>", block, re.I)
            visible = [f for f in fields if not re.search(r"type=[\"']?(hidden|submit|button|checkbox|radio)", f, re.I)]
            if re.search(r"method=[\"']?post", attrs, re.I) and not re.search(r"csrf|_token|@csrf", block, re.I):
                add("alta", "seguranca", p, ln, "formulário POST sem campo CSRF visível", root)
            if len(visible) > 7:
                add("media", "ux", p, ln, f"formulário com {len(visible)} campos (peça só o essencial e deixe o resto para depois)", root)
            if visible and len(re.findall(r"<label\b", block, re.I)) < len(visible):
                add("media", "ux", p, ln, "campos sem <label> visível (placeholder não substitui label)", root)
        if re.search(r"<html\b", t, re.I) and re.search(r"<head\b", t, re.I):
            if not re.search(r"<html[^>]*\blang=", t, re.I):
                add("baixa", "a11y", p, None, "<html> sem atributo lang", root)
            if not re.search(r"name=[\"']viewport", t, re.I):
                add("alta", "ux", p, None, "sem meta viewport (layout quebra no celular)", root)
            if not re.search(r"<title\b", t, re.I):
                add("media", "seo", p, None, "sem <title>", root)
            if not re.search(r"name=[\"']description", t, re.I):
                add("baixa", "seo", p, None, "sem meta description", root)
        for m in re.finditer(r"<nav\b[^>]*>(.*?)</nav>", t, re.S | re.I):
            k = len(re.findall(r"<a\b", m.group(1), re.I))
            if k > 9:
                add("baixa", "ux", p, lineno(t, m.start()), f"navegação com {k} links (excesso de escolhas)", root)
        if len(re.findall(r"\sonclick=|\sonchange=|\sstyle=", t)) > 15:
            add("info", "csp", p, None, "muitos handlers/estilos inline (atrapalham uma CSP restritiva)", root)
        if len(re.findall(r"<h1\b", t, re.I)) > 1:
            add("baixa", "escaneabilidade", p, None, "mais de um <h1> na mesma página", root)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max-routes", type=int, default=60)
    a = ap.parse_args()
    root = Path(a.root).resolve()
    stack = detect_stack(root)
    docs = [(d, (root / d).exists()) for d in DOCS]
    rts = routes(root)
    dbf, tables, fks, nots = database(root)
    flags = config_checks(root)
    nviews = ux_checks(root)
    if len(tables) > 3 and fks == 0:
        add("info", "dados", None, None, f"{len(tables)} tabelas e nenhuma chave estrangeira declarada (integridade só na aplicação?)", root)
    for p, names in nots[:6]:
        add("baixa", "dados", p, None, f"tabela(s) {', '.join(names)} sem created_at/updated_at", root)
    if not (root / "tests").is_dir() and not (root / "test").is_dir():
        add("media", "qualidade", None, None, "nenhuma pasta de testes encontrada", root)
    if not any(ok for d, ok in docs if d in ("README.md", "AGENTS.md")):
        add("media", "docs", None, None, "sem README.md nem AGENTS.md", root)
    F.sort(key=lambda f: (ORDER[f["sev"]], f["cat"], f["file"]))
    if a.json:
        print(json.dumps({"stack": stack, "docs": dict(docs), "routes": rts, "tables": tables,
                          "env_flags": flags, "findings": F}, ensure_ascii=False, indent=2))
        sys.exit(1 if any(f["sev"] == "alta" for f in F) else 0)
    print(f"# Inventário — {root.name}\n\n## Stack")
    for s in stack:
        print(f"- {s}")
    print("\n## Documentação")
    print("- presentes: " + (", ".join(d for d, ok in docs if ok) or "nenhuma"))
    print("- ausentes: " + (", ".join(d for d, ok in docs if not ok) or "nenhuma"))
    print(f"\n## Rotas ({len(rts)})")
    for r in rts[:a.max_routes]:
        print(f"- {r}")
    if len(rts) > a.max_routes:
        print(f"- … +{len(rts) - a.max_routes}")
    print(f"\n## Banco ({len(tables)} tabelas, {fks} chaves estrangeiras declaradas)")
    print("- " + (", ".join(tables) or "nenhuma migração ou .sql encontrada"))
    print(f"\n## Telas (views) analisadas: {nviews}")
    for sev, title in (("alta", "Alta"), ("media", "Média"), ("baixa", "Baixa"), ("info", "Info")):
        rows = [f for f in F if f["sev"] == sev]
        if not rows:
            continue
        print(f"\n## Achados: {title} ({len(rows)})")
        by = defaultdict(list)
        for f in rows:
            by[f["cat"]].append(f)
        for cat, items in by.items():
            print(f"- **{cat}** ({len(items)})")
            for f in items[:6]:
                loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
                print(f"  - {loc}: {f['msg']}")
            if len(items) > 6:
                print(f"  - … +{len(items) - 6} ocorrências")
    print("\nSão checagens estáticas: confirme cada achado e complemente com teste de uso real.")
    sys.exit(1 if any(f["sev"] == "alta" for f in F) else 0)


if __name__ == "__main__":
    main()
