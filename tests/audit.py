"""Accessibility / performance audit used for docs/QA-REPORT.md (not a pass/fail test).

    python3 tests/audit.py

Prints: WCAG contrast of the colour pairs the app uses, tap targets under 44x44 CSS px
on every screen, Devanagari text not inside a lang="mr"/"hi" element, file sizes and
first-render timings.
"""
import json
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from playwright.sync_api import sync_playwright  # noqa: E402

from conftest import CHROMIUM_ARGS, INIT_JS, start_server  # noqa: E402
from flows import seed_until  # noqa: E402
from people_data import ROOT, load_people  # noqa: E402


def lum(hex_):
    h = hex_.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def blend(fg, bg, alpha):
    f = [int(fg.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(bg.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(alpha * x + (1 - alpha) * y):02X}" for x, y in zip(f, b))


# (where, text colour, background, size_px, bold)
GREEN, GOLD, BG, CARD, SAND, MUTED, INK, MINT, TEAL = "#0F5257", "#F2A541", "#FBF6EE", "#FFFFFF", "#F1E8D8", "#5E716F", "#16302F", "#CFE3E3", "#16707A"
HERO_CIRCLE = blend(TEAL, GREEN, 0.45)
PAIRS = [
    ("Body text (ink on page bg)", INK, BG, 16, False),
    ("Muted text on page bg (tabs, labels, tag names)", MUTED, BG, 12, True),
    ("Muted text on white card", MUTED, CARD, 13, False),
    ("Locked person role (muted on sand)", MUTED, SAND, 11, False),
    ("White on peacock green (buttons, phrase card)", "#FFFFFF", GREEN, 18, True),
    ("Marigold pronunciation on green (.ro)", GOLD, GREEN, 18, True),
    ("Marigold label on green (hero 'START HERE', 12px)", GOLD, GREEN, 12, True),
    ("Marigold 'I said it in real life' on green", GOLD, GREEN, 18, True),
    ("Mint meaning on green", MINT, GREEN, 15, False),
    ("Mint on hero decorative circle", MINT, HERO_CIRCLE, 15, False),
    ("White on hero decorative circle", "#FFFFFF", HERO_CIRCLE, 24, True),
    ("Gold-ink on marigold (gold buttons)", "#2A1A00", GOLD, 18, True),
    ("White on teal chip (12px)", "#FFFFFF", TEAL, 12, True),
    ("Stars #995B00 on white (was #B26A00, 4.24:1)", "#995B00", CARD, 12, True),
    ("Hint text #7A4A00 on white sheet", "#7A4A00", CARD, 13, False),
    ("Note #5C3A00 on gold-soft", "#5C3A00", "#FDEBCB", 13, True),
    ("Tip #3A2600 on gold-soft", "#3A2600", "#FDEBCB", 14, False),
    ("Selected option green on #E6F0F0", GREEN, "#E6F0F0", 16, True),
    ("White on success #1E7A4F", "#FFFFFF", "#1E7A4F", 14, False),
    ("White on error #B3392F", "#FFFFFF", "#B3392F", 14, False),
    ("Toast white on ink", "#FFFFFF", INK, 14, True),
    ("Off-white brand #FAF7F2 vs ink", INK, "#FAF7F2", 16, False),
    ("Disabled 'play mine' icon gold-ink on sand", "#2A1A00", SAND, 18, False),
    ("Learn progress bar marigold vs track (non-text, 3:1)", GOLD, "#E9E2D6", 0, False),
    ("Option border #EADFCC vs bg (non-text, 3:1)", "#EADFCC", BG, 0, False),
]


def contrast_table():
    rows = []
    for where, fg, bg, size, bold in PAIRS:
        r = ratio(fg, bg)
        if size == 0:
            need = 3.0
        else:
            large = size >= 24 or (bold and size >= 18.66)
            need = 3.0 if large else 4.5
        rows.append((where, fg, bg, round(r, 2), need, "PASS" if r >= need else "FAIL"))
    return rows


TAP_JS = r"""() => [...document.querySelectorAll('button, a, summary, [role=button]')].filter(e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden').map(e => {
  const r = e.getBoundingClientRect();
  const label = (e.getAttribute('aria-label') || e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40);
  return {label, cls: e.className, w: Math.round(r.width), h: Math.round(r.height)};
}).filter(x => x.w < 44 || x.h < 44)"""

LANG_JS = r"""() => { const out = []; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const n = w.currentNode; if (!/[ऀ-ॿ]/.test(n.textContent)) continue;
    const el = n.parentElement; if (!el.getClientRects().length) continue;
    const l = el.closest('[lang]').getAttribute('lang');
    if (l !== 'mr' && l !== 'hi') out.push(n.textContent.trim().slice(0, 40)); }
  return out; }"""

UNLABELLED_JS = r"""() => [...document.querySelectorAll('button')].filter(b => b.getClientRects().length && !(b.getAttribute('aria-label') || b.textContent.trim())).length"""


def audit_screens(base, people):
    found_tap, found_lang, unlabelled = {}, {}, 0
    with sync_playwright() as p:
        b = p.chromium.launch(args=CHROMIUM_ARGS)
        ctx = b.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script(INIT_JS)
        pg = ctx.new_page()
        pg.clock.install()

        def snap(name):
            nonlocal unlabelled
            for t in pg.evaluate(TAP_JS):
                found_tap.setdefault((t["label"], t["w"], t["h"]), name)
            for t in pg.evaluate(LANG_JS):
                found_lang.setdefault(t, name)
            unlabelled += pg.evaluate(UNLABELLED_JS)

        pg.goto(base + "index.html"); snap("setup")
        pg.evaluate("s => localStorage.setItem('pontalk_v2', s)", json.dumps(seed_until(people, 2, lang="hi")))
        pg.reload(); snap("home")
        pg.click('#tabs [data-v="people"]'); snap("people")
        pg.click('#tabs [data-v="practice"]')
        pg.eval_on_selector_all("details.basics", "ds => ds.forEach(d => d.open = true)"); snap("practice")
        pg.click("#startReview")
        for _ in range(3):
            snap("quiz"); pg.locator("#qopts .qopt").first.click(); snap("quiz feedback"); pg.click('#qnext [data-q="next"]')
        pg.click('#v-quiz [data-q="close"]'); pg.click('#tabs [data-v="home"]')
        pg.click("#heroGo"); snap("visit intro")
        pg.click('#v-visit [data-a="learn"]'); snap("learn")
        for _ in people[2]["phrases"]:
            pg.click('#v-visit [data-a="gotit"]')
        for _ in range(100):
            pg.clock.run_for(300)
            if pg.locator("#sheet .choice").count():
                break
        snap("conversation")
        b.close()
    return found_tap, found_lang, unlabelled


def perf(base):
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=CHROMIUM_ARGS)
        for label, throttle in (("unthrottled", None), ("4x CPU slowdown", 4)):
            vals = []
            for _ in range(3):
                ctx = b.new_context(viewport={"width": 390, "height": 844})
                pg = ctx.new_page()
                if throttle:
                    cdp = ctx.new_cdp_session(pg)
                    cdp.send("Emulation.setCPUThrottlingRate", {"rate": throttle})
                pg.goto(base + "index.html")
                pg.wait_for_selector(".view.on")
                vals.append(pg.evaluate("""() => { const n = performance.getEntriesByType('navigation')[0];
                   const fcp = performance.getEntriesByName('first-contentful-paint')[0];
                   return {dcl: Math.round(n.domContentLoadedEventEnd), load: Math.round(n.loadEventEnd), fcp: fcp ? Math.round(fcp.startTime) : null}; }"""))
                ctx.close()
            out[label] = vals
        b.close()
    return out


def main():
    srv, base = start_server()
    people = load_people()
    html = (ROOT / "index.html").read_bytes()
    font = sum(len(m) for m in re.findall(rb"data:font/woff2;base64,[A-Za-z0-9+/=]+", html))
    import gzip
    print("## Sizes")
    print(f"index.html: {len(html)} bytes ({len(gzip.compress(html))} gzipped); embedded font base64: {font} bytes ({font * 100 // len(html)}%)")
    print("\n## Contrast")
    for r in contrast_table():
        print(" | ".join(map(str, r)))
    tap, lang, unl = audit_screens(base, people)
    print("\n## Tap targets < 44x44")
    for (label, w, h), where in tap.items():
        print(f"{where}: '{label}' {w}x{h}")
    print("\n## Devanagari not inside lang=mr/hi")
    for t, where in lang.items():
        print(f"{where}: {t}")
    print(f"\nUnlabelled buttons: {unl}")
    print("\n## First render (ms)")
    print(json.dumps(perf(base), indent=1))
    srv.shutdown()


if __name__ == "__main__":
    main()
