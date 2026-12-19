#!/usr/bin/env python3
"""Teste de responsividade: abre as páginas em vários tamanhos de tela com
Playwright, detecta overflow horizontal, alvos de toque pequenos, fonte minúscula,
erros de console e recursos 404, salva screenshots e analisa o CSS estaticamente.

Uso:
  python3 responsive_audit.py --root . --paths /,/login,/contato
  python3 responsive_audit.py --url https://meusite.com --paths /,/sobre
  python3 responsive_audit.py --css-only --root .

Requer (exceto --css-only):  pip install playwright && playwright install chromium
"""
import argparse
import json
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

VIEWPORTS = [("mobile-320", 320, 640), ("mobile-375", 375, 812),
             ("tablet-768", 768, 1024), ("laptop-1024", 1024, 768),
             ("desktop-1440", 1440, 900)]

PROBE = r"""
() => {
  const vw = document.documentElement.clientWidth;
  const sel = el => { if (el.id) return '#' + el.id;
    let s = el.tagName.toLowerCase();
    if (el.classList.length) s += '.' + [...el.classList].slice(0, 2).join('.');
    return s; };
  const visible = el => { const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0; };
  const clipped = el => { for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
      const o = getComputedStyle(p).overflowX;
      if (['auto', 'scroll', 'hidden'].includes(o) && p.getBoundingClientRect().right <= vw + 1) return true; }
    return false; };
  const overflow = [], tiny = [], small = [];
  for (const el of document.querySelectorAll('body *')) {
    if (!visible(el)) continue;
    const r = el.getBoundingClientRect();
    if ((r.right > vw + 1 || r.left < -1) && !clipped(el) && getComputedStyle(el).position !== 'fixed')
      overflow.push({sel: sel(el), left: Math.round(r.left), right: Math.round(r.right)});
    if (el.matches('a,button,input:not([type=hidden]),select,textarea,[role=button]')) {
      const m = Math.min(r.width, r.height);
      if (m < 24) tiny.push(sel(el)); else if (m < 44) small.push(sel(el)); }
  }
  const fonts = [];
  for (const el of document.querySelectorAll('body *')) {
    if (!visible(el) || !el.childNodes.length) continue;
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 2);
    if (own && parseFloat(getComputedStyle(el).fontSize) < 12) fonts.push(sel(el)); }
  const meta = document.querySelector('meta[name=viewport]');
  return {vw, scrollWidth: document.documentElement.scrollWidth,
          viewportMeta: meta ? meta.content : null,
          overflow: overflow.slice(0, 12), overflowCount: overflow.length,
          tinyTargets: tiny.slice(0, 8), tinyCount: tiny.length, smallCount: small.length,
          smallFonts: [...new Set(fonts)].slice(0, 8), fontCount: fonts.length};
}
"""


def port_open(port):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


def start_server(root: Path, port=8089):
    php = shutil.which("php")
    if (root / "public" / "index.php").exists() and php:
        cmd = [php, "-S", f"127.0.0.1:{port}", "-t", str(root / "public")]
    elif php and any(root.glob("*.php")):
        cmd = [php, "-S", f"127.0.0.1:{port}", "-t", str(root)]
    else:
        docroot = root / "public" if (root / "public").is_dir() else root
        if not php:
            print("AVISO: php não encontrado; servindo arquivos estáticos "
                  f"de {docroot} (páginas .php não serão executadas). "
                  "Use --url com o site rodando.", file=sys.stderr)
        cmd = [sys.executable, "-m", "http.server", str(port), "-d", str(docroot)]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(40):
        if port_open(port):
            return proc, f"http://127.0.0.1:{port}"
        time.sleep(0.25)
    proc.terminate()
    sys.exit("Não consegui subir o servidor local. Use --url com o site já rodando.")


def static_css(root: Path):
    issues = []
    files = [p for p in root.rglob("*.css")
             if not any(x in p.parts for x in ("node_modules", "vendor", ".git", "writable"))
             and not p.name.endswith(".min.css")]
    for f in files:
        txt = re.sub(r"/\*.*?\*/", "", f.read_text("utf-8", "replace"), flags=re.S)
        rel = f.relative_to(root)
        if "@media" not in txt and len(txt) > 1500:
            issues.append(f"{rel}: nenhuma @media query (CSS grande sem breakpoints)")
        if re.search(r"\b100vw\b", txt):
            issues.append(f"{rel}: usa 100vw (causa scroll horizontal por causa da barra de rolagem)")
        if re.search(r"(body|html)\s*\{[^}]*overflow-x\s*:\s*hidden", txt):
            issues.append(f"{rel}: overflow-x:hidden em body/html (esconde o problema, não resolve)")
        for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", txt):
            sel, body = m.group(1).strip(), m.group(2)
            w = re.search(r"(?<![-\w])width\s*:\s*(\d{3,4})px", body)
            if w and int(w.group(1)) > 480 and not re.search(r"max-width|min-width", body):
                issues.append(f"{rel}: `{sel[:60]}` width:{w.group(1)}px fixo sem max-width")
    return files, issues[:40]


def run_browser(base, paths, outdir: Path):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("Playwright ausente: pip install playwright && playwright install chromium")
    outdir.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for path in paths:
            url = base.rstrip("/") + (path if path.startswith("/") else "/" + path)
            for name, w, h in VIEWPORTS:
                ctx = browser.new_context(viewport={"width": w, "height": h},
                                          is_mobile=w < 768, has_touch=w < 768)
                page = ctx.new_page()
                errors, failed = [], []
                page.on("console", lambda m: errors.append(m.text[:160]) if m.type == "error" else None)
                page.on("response", lambda r: failed.append(f"{r.status} {r.url[:120]}")
                        if r.status >= 400 else None)
                try:
                    page.goto(url, wait_until="networkidle", timeout=30000)
                    data = page.evaluate(PROBE)
                    slug = re.sub(r"\W+", "_", path.strip("/")) or "home"
                    shot = outdir / f"{slug}-{name}.png"
                    page.screenshot(path=str(shot), full_page=True)
                    data.update(shot=str(shot))
                except Exception as exc:  # noqa: BLE001
                    data = {"error": str(exc)[:200]}
                data.update(url=url, viewport=name, console=errors[:5], http=failed[:5])
                results.append(data)
                ctx.close()
        browser.close()
    return results


def report(results, css_files, css_issues):
    problems = 0
    print("# Teste de responsividade\n")
    print("## 1. CSS (análise estática)")
    print(f"- {len(css_files)} arquivos CSS analisados")
    for i in css_issues:
        print(f"- ⚠️ {i}")
    problems += len(css_issues)
    if not results:
        return problems
    print("\n## 2. Páginas por tamanho de tela")
    for r in results:
        head = f"### {r['url']} @ {r['viewport']}"
        if "error" in r:
            print(f"{head}\n- ❌ falhou ao carregar: {r['error']}")
            problems += 1
            continue
        lines = []
        if r["scrollWidth"] > r["vw"] + 1:
            lines.append(f"❌ scroll horizontal: conteúdo {r['scrollWidth']}px > tela {r['vw']}px")
        if r["overflowCount"]:
            sample = ", ".join(f"{o['sel']}(→{o['right']}px)" for o in r["overflow"][:6])
            lines.append(f"❌ {r['overflowCount']} elementos vazam da tela: {sample}")
        if not r["viewportMeta"]:
            lines.append("❌ falta <meta name=viewport>")
        elif re.search(r"user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0)?\b", r["viewportMeta"]):
            lines.append("⚠️ viewport bloqueia zoom (acessibilidade)")
        if r["vw"] <= 768:
            if r["tinyCount"]:
                lines.append(f"⚠️ {r['tinyCount']} alvos de toque < 24px: {', '.join(r['tinyTargets'][:5])}")
            if r["smallCount"]:
                lines.append(f"ℹ️ {r['smallCount']} alvos de toque entre 24 e 44px")
            if r["fontCount"]:
                lines.append(f"⚠️ {r['fontCount']} textos < 12px: {', '.join(r['smallFonts'][:5])}")
        lines += [f"⚠️ console: {c}" for c in r["console"]]
        lines += [f"⚠️ HTTP {h}" for h in r["http"]]
        print(head)
        print("\n".join(f"- {l}" for l in lines) if lines else "- ✅ ok")
        print(f"- screenshot: {r['shot']}")
        problems += sum(1 for l in lines if l.startswith("❌"))
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--url", help="site já em execução (pula o servidor local)")
    ap.add_argument("--paths", default="/", help="rotas separadas por vírgula")
    ap.add_argument("--out", default="qa-screenshots")
    ap.add_argument("--css-only", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    css_files, css_issues = static_css(root)
    results, proc = [], None
    if not a.css_only:
        base = a.url
        if not base:
            proc, base = start_server(root)
        try:
            results = run_browser(base, [p.strip() for p in a.paths.split(",") if p.strip()],
                                  Path(a.out))
        finally:
            if proc:
                proc.terminate()
    if a.json:
        print(json.dumps({"css": css_issues, "pages": results}, ensure_ascii=False, indent=2))
        sys.exit(0)
    sys.exit(1 if report(results, css_files, css_issues) else 0)


if __name__ == "__main__":
    main()
