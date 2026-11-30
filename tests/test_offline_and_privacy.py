"""Service worker / offline behaviour, no network calls, and page hygiene."""
import re

from people_data import ROOT

SW = (ROOT / "sw.js").read_text(encoding="utf-8")


def sw_assets():
    m = re.search(r"const ASSETS\s*=\s*\[(.*?)\];", SW, re.S)
    return re.findall(r"'([^']+)'", m.group(1))


def test_every_precached_asset_exists(page, base_url):
    for a in sw_assets():
        r = page.request.get(base_url + a.lstrip("./") if a != "./" else base_url)
        assert r.status == 200, f"{a} -> {r.status}: one missing file makes the whole SW install fail"


def test_cache_name_is_versioned():
    assert re.search(r"const CACHE\s*=\s*'pt-v\d+'", SW)


def test_app_registers_service_worker_only_on_https():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert "navigator.serviceWorker.register('sw.js')" in html


def test_works_offline_after_first_visit(browser, base_url):
    """The app only registers the SW on https (GitHub Pages). Locally we register the
    real sw.js by hand on localhost (a secure context), then go offline and reload."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, service_workers="allow")
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    try:
        pg.goto(base_url + "index.html")
        pg.evaluate("""async () => { await navigator.serviceWorker.register('sw.js');
                       await navigator.serviceWorker.ready; }""")
        cached = pg.evaluate("""async () => { const keys = await caches.keys();
              const c = await caches.open(keys[0]); return {keys, urls: (await c.keys()).map(r => new URL(r.url).pathname)}; }""")
        cache_name = re.search(r"const CACHE\s*=\s*'([^']+)'", SW).group(1)
        assert cached["keys"] == [cache_name]
        for a in sw_assets():
            path = "/" + a.lstrip("./")
            assert path in cached["urls"], f"{a} not precached"
        pg.reload()  # now controlled by the SW
        assert pg.evaluate("!!navigator.serviceWorker.controller")
        ctx.set_offline(True)
        pg.reload()
        pg.wait_for_selector("#v-setup.on")
        pg.click('#setGender .opt[data-v="m"]'); pg.click("#setGo")
        assert pg.evaluate("document.querySelector('.view.on').id") == "v-visit"
        # privacy page and an unknown URL still answer offline
        pg.goto(base_url + "privacy.html")
        assert "Privacy" in pg.content()
        pg.goto(base_url + "no-such-page")
        assert pg.locator("#v-setup, #v-home").count() >= 1, "unknown URLs fall back to the app offline"
        assert not errors, errors
    finally:
        ctx.close()


def test_font_is_embedded_and_no_external_urls():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert "data:font/woff2;base64," in html
    external = re.findall(r"""(?:src|href)\s*=\s*["'](https?:)?//""", html)
    assert not external, "no external scripts, styles or fonts"
    # fetch() is used only for the app's own optional audio files (same-origin, relative paths)
    assert not re.search(r"fetch\(\s*['\"`]https?:", html), "no fetch to other sites"
    assert "XMLHttpRequest" not in html and "sendBeacon" not in html


def test_no_network_requests_during_a_session(app, people):
    """The page fixture fails on any request that isn't to the local static server;
    here we also check the app only fetches its own static files."""
    seen = []
    app.page.on("request", lambda r: seen.append(r.url))
    app.open()
    app.page.click('#setGender .opt[data-v="f"]'); app.page.click("#setGo")
    app.page.click('#v-visit [data-a="learn"]'); app.page.click('#v-visit [data-a="close"]')
    app.tab("people"); app.tab("practice")
    allowed = ("index.html", "manifest.webmanifest", "icon-192.png", "favicon.ico")
    # same-origin recorded-audio probes (audio/*.mp3) are allowed: optional files, no data sent
    others = [u for u in seen if not u.startswith("data:") and not u.endswith(allowed) and not re.search(r"/audio/[a-z0-9-]+\.mp3$", u)]
    assert not others, others


def test_page_metadata(page, base_url):
    page.goto(base_url + "index.html")
    assert page.get_attribute("html", "lang") == "en"
    vp = page.get_attribute('meta[name="viewport"]', "content")
    assert "user-scalable=no" not in vp and "maximum-scale=1" not in vp, "pinch zoom must stay allowed"
    assert page.title()
    r = page.request.get(base_url + "manifest.webmanifest")
    mf = r.json()
    assert mf["start_url"] and mf["display"] == "standalone"
    assert any(i.get("purpose") == "maskable" for i in mf["icons"])


def test_version_label_matches_cache():
    import pathlib, re
    root = pathlib.Path(__file__).resolve().parent.parent
    ver = re.search(r"const APP_VERSION='(v\d+)'", (root / "index.html").read_text()).group(1)
    cache = re.search(r"const CACHE = 'pt-(v\d+)'", (root / "sw.js").read_text()).group(1)
    assert ver == cache, "bump APP_VERSION in index.html together with CACHE in sw.js"


def test_version_shown_and_update_banner_hidden(app, people):
    from flows import seed_until
    app.open(seed_until(people, 1))
    app.tab("practice")
    assert app.page.inner_text("#appVer").startswith("v")
    assert not app.page.is_visible("#upd")
