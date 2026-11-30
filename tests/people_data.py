"""Read the PEOPLE content array out of index.html WITHOUT changing the app.

PEOPLE is block-scoped (inside `{ ... }` in the page script), so the page never
exposes it. We take the array literal from the source text and evaluate it on
its own: in Node if available, otherwise in a blank Chromium page.
"""
import json
import pathlib
import shutil
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
MARKER = "const PEOPLE="


def extract_literal(src: str) -> str:
    """Return the text of the array literal assigned to PEOPLE (bracket-matched,
    skipping over strings, template literals and comments)."""
    start = src.index(MARKER)
    i = src.index("[", start)
    depth, n = 0, len(src)
    j = i
    while j < n:
        c = src[j]
        if c in "'\"`":
            q = c
            j += 1
            while j < n and src[j] != q:
                j += 2 if src[j] == "\\" else 1
        elif src.startswith("//", j):
            j = src.index("\n", j)
        elif src.startswith("/*", j):
            j = src.index("*/", j) + 1
        elif c in "[{(":
            depth += 1
        elif c in "]})":
            depth -= 1
            if depth == 0:
                return src[i:j + 1]
        j += 1
    raise ValueError("Unterminated PEOPLE array literal")


def _eval_node(literal: str):
    code = ("let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{"
            "const v=(0,eval)('('+s+')');process.stdout.write(JSON.stringify(v));});")
    out = subprocess.run(["node", "-e", code], input=literal, capture_output=True,
                         text=True, check=True, timeout=60)
    return json.loads(out.stdout)


def _eval_browser(literal: str):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            page = b.new_page()
            return page.evaluate("s => JSON.parse(JSON.stringify((0, eval)('(' + s + ')')))", literal)
        finally:
            b.close()


_CACHE = None


def load_people():
    global _CACHE
    if _CACHE is None:
        literal = extract_literal(INDEX.read_text(encoding="utf-8"))
        _CACHE = _eval_node(literal) if shutil.which("node") else _eval_browser(literal)
    return _CACHE


def hid(text):
    """Same hash as hid() in index.html: FNV-1a 32-bit over UTF-16 code units, base36."""
    h = 0x811c9dc5
    b = str(text).encode("utf-16-le")
    for i in range(0, len(b), 2):
        h ^= b[i] | (b[i + 1] << 8)
        h = (h * 16777619) & 0xffffffff
    d = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = ""
    while True:
        h, r = divmod(h, 36)
        out = d[r] + out
        if not h:
            return out


def pkey(p, i):
    """Progress key for phrase i of person p (stable across reordering)."""
    return f"{p['id']}:{hid(p['phrases'][i][0])}"


def core(p):
    """Phrases a first visit teaches: the conversation's correct answers, in phrase order."""
    return sorted({s["you"][0] for s in p["talk"] if "you" in s})


def form(ph, female):
    """Mirror of the app's form(): [marathi, pronunciation] for the learner's gender."""
    if female and len(ph) > 5 and ph[5]:
        return ph[5]
    return [ph[0], ph[1]]


def meaning(ph, hindi):
    return f"{ph[3]} · {ph[2]}" if hindi else ph[2]


if __name__ == "__main__":
    ppl = load_people()
    print(len(ppl), "people:", ", ".join(p["id"] for p in ppl))
