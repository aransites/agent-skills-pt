#!/usr/bin/env python3
"""Auditoria de PHP: lint (php -l), logs recentes, mudanças recentes no git
e padrões perigosos. Só usa a biblioteca padrão do Python.

Uso:
  python3 php_audit.py [RAIZ] [--days 7] [--log caminho.log] [--deep] [--json]
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

EXCLUDE_DIRS = {"vendor", "node_modules", ".git", "writable", "storage",
                "cache", "build", "dist", "_support"}
LOG_GLOBS = ["writable/logs/*.log", "storage/logs/*.log", "wp-content/debug.log",
             "error_log", "php_error.log", "php_errors.log", "logs/*.log",
             "log/*.log", "public/error_log", "public_html/error_log"]
SEVERITY = {"EMERGENCY": 5, "ALERT": 5, "CRITICAL": 5, "FATAL": 5, "PARSE": 5,
            "UNCAUGHT": 5, "ERROR": 4, "EXCEPTION": 4, "WARNING": 3,
            "DEPRECATED": 2, "NOTICE": 2}
LEVEL_RE = re.compile(r"(EMERGENCY|ALERT|CRITICAL|Fatal error|Parse error|Uncaught|"
                      r"ERROR|Exception|Warning|WARNING|Deprecated|Notice)", re.I)
TS_RES = [
    (re.compile(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})"), "%Y-%m-%d %H:%M:%S"),
    (re.compile(r"\[(\d{2}-[A-Za-z]{3}-\d{4} \d{2}:\d{2}:\d{2})"), "%d-%b-%Y %H:%M:%S"),
]
FILE_LINE_RE = re.compile(r"(/[^\s:()'\"]+\.php)(?: on line |:|\()(\d+)")

PATTERNS = [
    ("alta", "SQL com dado da requisição (injeção de SQL)",
     r"(query|execute|prepare)\s*\([^;]*\$_(GET|POST|REQUEST|COOKIE)"),
    ("media", "SQL montado por concatenação/interpolação",
     r"[\"']\s*(SELECT|UPDATE|DELETE|INSERT)\b[^\"']*[\"']\s*\.\s*\$|"
     r"\"\s*(SELECT|UPDATE|DELETE|INSERT)\b[^\"]*\$\w"),
    ("alta", "include/require com dado do usuário (LFI)",
     r"\b(include|require)(_once)?\b[^;]*\$_(GET|POST|REQUEST)"),
    ("alta", "eval()", r"\beval\s*\("),
    ("alta", "unserialize() em dado do usuário",
     r"unserialize\s*\([^)]*\$_(GET|POST|REQUEST|COOKIE)"),
    ("media", "echo de entrada sem escape (XSS)",
     r"\b(echo|print)\b(?![^;]*(htmlspecialchars|esc\(|\be\())[^;]*\$_(GET|POST|REQUEST|COOKIE)"),
    ("media", "Funções mysql_* (removidas no PHP 7+)",
     r"\bmysql_(query|connect|fetch_\w+|escape_string|real_escape_string|num_rows|close|select_db)\s*\("),
    ("media", "create_function/each() (removidos no PHP 8)",
     r"(?<![>:\w$])(create_function|each)\s*\("),
    ("media", "Erros ocultos ou exibidos ao público",
     r"error_reporting\s*\(\s*0\s*\)|ini_set\s*\(\s*['\"]display_errors['\"]\s*,\s*['\"]?(1|on|true)"),
    ("baixa", "md5/sha1 usado para senha",
     r"\b(md5|sha1)\s*\([^)]*pass"),
]
COMPILED = [(sev, name, re.compile(rx, re.I)) for sev, name, rx in PATTERNS]


REDACT = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "***@***"),
    (re.compile(r"(?i)\b(bearer|token|api[_-]?key|secret|passw(?:or)?d|authorization)\b"
                r"(\s*[:=]\s*|\s+)[^\s,;'\"&]{4,}"), r"\1\2***"),
    (re.compile(r"\b[A-Fa-f0-9]{32,}\b"), "***"),
    (re.compile(r"\b(?=[A-Za-z0-9_\-]*\d)(?=[A-Za-z0-9_\-]*[A-Za-z])[A-Za-z0-9_\-]{32,}\b"), "***"),
]


def redact(text: str) -> str:
    """Mascara e-mails, tokens e senhas óbvios antes de mostrar trechos de log."""
    for rx, rep in REDACT:
        text = rx.sub(rep, text)
    return text


def detect_framework(root: Path) -> str:
    if (root / "spark").exists() and (root / "app" / "Config").exists():
        return "CodeIgniter 4"
    if (root / "artisan").exists():
        return "Laravel"
    if (root / "wp-config.php").exists():
        return "WordPress"
    if (root / "system" / "core" / "CodeIgniter.php").exists():
        return "CodeIgniter 3"
    return "PHP genérico"


def iter_php(root: Path):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in EXCLUDE_DIRS]
        for fn in fns:
            if fn.endswith((".php", ".phtml")):
                yield Path(dp) / fn


def lint_one(php, path):
    try:
        p = subprocess.run([php, "-l", str(path)], capture_output=True,
                           text=True, timeout=30)
    except Exception as exc:  # noqa: BLE001
        return path, "erro", str(exc)
    out = (p.stdout + p.stderr).strip()
    if p.returncode != 0:
        return path, "erro", out.splitlines()[0] if out else "falha no lint"
    if re.search(r"(Deprecated|Warning)", out):
        return path, "aviso", out.splitlines()[0]
    return path, "ok", ""


def parse_ts(line):
    for rx, fmt in TS_RES:
        m = rx.search(line)
        if m:
            try:
                return datetime.strptime(m.group(1), fmt)
            except ValueError:
                pass
    return None


def tail(path: Path, max_bytes=5_000_000):
    with open(path, "rb") as fh:
        size = fh.seek(0, 2)
        fh.seek(max(0, size - max_bytes))
        return fh.read().decode("utf-8", "replace").splitlines()


def collect_logs(root: Path, extra, days):
    since = datetime.now() - timedelta(days=days)
    files = set()
    for g in LOG_GLOBS:
        files.update(p for p in root.glob(g) if p.is_file())
    files.update(Path(x) for x in extra if Path(x).is_file())
    groups = defaultdict(lambda: {"count": 0, "last": None, "sample": "",
                                  "file": None, "line": None, "sev": 0, "log": ""})
    for f in sorted(files):
        if datetime.fromtimestamp(f.stat().st_mtime) < since:
            continue
        for line in tail(f):
            ts = parse_ts(line)
            if ts is None or ts < since:
                continue
            m = LEVEL_RE.search(line)
            if not m:
                continue
            level = m.group(1).split()[0].upper()
            sev = SEVERITY.get(level, 3)
            if sev < 3:
                continue
            msg = re.sub(r"^.*?(-->|\]:|\]\s)", "", line, count=1).strip() or line
            msg = redact(msg)
            key = re.sub(r"\d+|0x[0-9a-f]+", "N", msg)[:180]
            g = groups[(sev, key)]
            g["count"] += 1
            g["sample"] = msg[:300]
            g["log"] = str(f.relative_to(root)) if f.is_relative_to(root) else str(f)
            if g["last"] is None or ts > g["last"]:
                g["last"] = ts
            fl = FILE_LINE_RE.search(line)
            if fl:
                g["file"], g["line"] = fl.group(1), int(fl.group(2))
    return groups


def git_changed(root: Path, days):
    if not (root / ".git").exists() or not shutil.which("git"):
        return set(), set()
    def run(*a):
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True,
                              text=True).stdout.splitlines()
    recent = {x for x in run("log", f"--since={days}.days", "--name-only",
                              "--pretty=format:") if x.endswith((".php", ".phtml"))}
    dirty = {x[3:].strip() for x in run("status", "--porcelain")
             if x[3:].strip().endswith((".php", ".phtml"))}
    return recent, dirty


def scan_patterns(files):
    hits = []
    for f in files:
        try:
            if f.stat().st_size > 1_000_000:
                continue
            lines = f.read_text("utf-8", "replace").splitlines()
        except OSError:
            continue
        for i, line in enumerate(lines, 1):
            s = line.strip()
            if not s or s.startswith(("//", "#", "*", "/*")):
                continue
            for sev, name, rx in COMPILED:
                if rx.search(line):
                    hits.append({"sev": sev, "name": name, "file": str(f), "line": i,
                                 "code": s[:140]})
    return hits


def run_deep(root: Path):
    out = {}
    for tool, args in (("phpstan", ["analyse", "--no-progress", "--error-format=raw"]),
                       ("phpunit", ["--no-progress"])):
        exe = root / "vendor" / "bin" / tool
        if exe.exists():
            p = subprocess.run(["php", str(exe), *args], cwd=root, capture_output=True,
                               text=True, timeout=600)
            out[tool] = {"rc": p.returncode, "tail": (p.stdout + p.stderr)[-2500:]}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--log", action="append", default=[])
    ap.add_argument("--deep", action="store_true", help="roda phpstan/phpunit se existirem")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    root = Path(a.root).resolve()

    php = shutil.which("php")
    files = sorted(iter_php(root))
    recent, dirty = git_changed(root, a.days)
    changed_abs = {str((root / r).resolve()) for r in recent | dirty}

    lint = {"erro": [], "aviso": [], "ok": 0}
    if php:
        with ThreadPoolExecutor(max_workers=8) as ex:
            for path, st, msg in ex.map(lambda p: lint_one(php, p), files):
                if st == "ok":
                    lint["ok"] += 1
                else:
                    lint[st].append((str(path.relative_to(root)), msg))
    logs = collect_logs(root, a.log, a.days)
    hits = scan_patterns(files)
    deep = run_deep(root) if a.deep and php else {}

    ranked = sorted(logs.items(), key=lambda kv: (-kv[0][0], kv[1]["last"] or datetime.min),
                    reverse=False)
    ranked.sort(key=lambda kv: (kv[0][0], kv[1]["last"] or datetime.min), reverse=True)

    if a.json:
        print(json.dumps({"framework": detect_framework(root), "lint": lint,
                          "logs": [dict(v, last=str(v["last"])) for _, v in ranked],
                          "patterns": hits, "deep": deep}, ensure_ascii=False, indent=2))
    else:
        print(f"# Auditoria PHP — {root.name}")
        print(f"- Framework: {detect_framework(root)}")
        print(f"- PHP: {php or 'NÃO ENCONTRADO (lint pulado; instale php-cli)'}")
        print(f"- Arquivos PHP: {len(files)} | alterados nos últimos {a.days} dias/não commitados: "
              f"{len(changed_abs)}")
        print("\n## 1. Erros de sintaxe (php -l)")
        if not php:
            print("- pulado: php não está no PATH")
        elif not lint["erro"]:
            print(f"- nenhum erro em {lint['ok'] + len(lint['aviso'])} arquivos")
        for f, m in lint["erro"]:
            print(f"- ❌ {f}: {m}")
        for f, m in lint["aviso"][:15]:
            print(f"- ⚠️ {f}: {m}")
        print(f"\n## 2. Erros reportados nos logs (últimos {a.days} dias)")
        if not ranked:
            print("- nenhum log recente encontrado (use --log caminho/do/log)")
        for (sev, _), g in ranked[:20]:
            tag = "🔴" if sev >= 4 else "🟡"
            recent_flag = ""
            if g["file"]:
                for c in changed_abs:
                    if g["file"].endswith(c[len(str(root)):]) or c.endswith(g["file"][-40:]):
                        recent_flag = " — **arquivo alterado recentemente**"
                        break
            loc = f" ({g['file']}:{g['line']})" if g["file"] else ""
            print(f"- {tag} x{g['count']} última em {g['last']:%d/%m %H:%M}{loc}{recent_flag}\n"
                  f"  `{g['sample']}`  [{g['log']}]")
        print("\n## 3. Padrões de risco no código")
        order = {"alta": 0, "media": 1, "baixa": 2}
        shown = 0
        for h in sorted(hits, key=lambda h: (order[h["sev"]],
                                             str(Path(h["file"])) not in changed_abs)):
            rel = Path(h["file"]).relative_to(root)
            star = " ⭐recente" if h["file"] in changed_abs else ""
            print(f"- [{h['sev']}] {h['name']} — {rel}:{h['line']}{star}\n  `{h['code']}`")
            shown += 1
            if shown >= 40:
                print(f"- … mais {len(hits) - 40} ocorrências (use --json)")
                break
        if not hits:
            print("- nenhum padrão suspeito encontrado")
        for tool, r in deep.items():
            print(f"\n## {tool} (rc={r['rc']})\n```\n{r['tail']}\n```")
    sys.exit(1 if lint["erro"] or any(k[0] >= 5 for k in logs) else 0)


if __name__ == "__main__":
    main()
