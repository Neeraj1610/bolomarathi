"""Shared fixtures for the Pontalk end-to-end suite.

* Serves the repo root over http on localhost (run_all.py starts the server and
  passes PONTALK_BASE_URL; running pytest directly starts one here instead).
* One Chromium per session with fake mic + autoplay allowed.
* Every test page fails at teardown on any console error, uncaught exception
  or request to a host other than the local server (the app must make no
  network calls).
* speechSynthesis.speak is replaced by a recorder (window.__spoken), so tests
  can assert what the app tried to say without depending on installed voices.
"""
import functools
import http.server
import json
import os
import socketserver
import threading
import time

import pytest
from playwright.sync_api import sync_playwright

from people_data import ROOT, load_people

CHROMIUM_ARGS = [
    "--use-fake-ui-for-media-stream",
    "--use-fake-device-for-media-stream",
    "--autoplay-policy=no-user-gesture-required",
]
WIDTH, HEIGHT = 390, 844

INIT_JS = r"""
(() => {
  window.__spoken = [];
  if (window.speechSynthesis) {
    window.speechSynthesis.speak = function (u) {
      window.__spoken.push({text: u.text, rate: u.rate, lang: u.lang});
    };
  }
  window.__audios = [];
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () {
    if (!window.__audios.includes(this)) window.__audios.push(this);
    return play.apply(this, arguments);
  };
  window.__streams = [];
  if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
    const gum = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    navigator.mediaDevices.getUserMedia = async (c) => { const s = await gum(c); window.__streams.push(s); return s; };
  }
})();
"""

STORAGE_KEY = "pontalk_v2"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class _Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def start_server():
    handler = functools.partial(_QuietHandler, directory=str(ROOT))
    srv = _Server(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


@pytest.fixture(scope="session")
def base_url():
    url = os.environ.get("PONTALK_BASE_URL")
    if url:
        yield url if url.endswith("/") else url + "/"
        return
    srv, url = start_server()
    yield url
    srv.shutdown()


@pytest.fixture(scope="session")
def people():
    return load_people()


def pytest_generate_tests(metafunc):
    if "person_index" in metafunc.fixturenames:
        ppl = load_people()
        metafunc.parametrize("person_index", range(len(ppl)), ids=[p["id"] for p in ppl])


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(args=CHROMIUM_ARGS)
        yield b
        b.close()


def default_state(**over):
    s = {"setup": {"lang": "en", "gender": "m"}, "learned": {}, "review": {}, "done": {},
         "stars": {}, "best": None, "days": []}
    s.update(over)
    return s


class App:
    """Thin driver around a Playwright page pointed at the app."""

    def __init__(self, page, base_url, people):
        self.page, self.base, self.people = page, base_url, people

    # ---- loading / state ----
    def open(self, state=None):
        """Load the app. state=None: fresh first run. Otherwise a dict saved to
        localStorage before the app script runs."""
        self.page.goto(self.base + "index.html")
        self.page.evaluate("k => localStorage.clear()", STORAGE_KEY)
        if state is not None:
            self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORAGE_KEY, json.dumps(state)])
        self.page.reload()
        self.page.wait_for_selector(".view.on")
        return self

    def state(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", STORAGE_KEY) or "null")

    def view(self):
        return self.page.evaluate("document.querySelector('.view.on').id")

    def tabs_visible(self):
        return self.page.is_visible("#tabs")

    def toast_text(self):
        self.page.wait_for_selector("#toast.show")
        return self.page.inner_text("#toast")

    def spoken(self):
        return [s["text"] for s in self.page.evaluate("window.__spoken")]

    def tab(self, name):
        self.page.click(f'#tabs button[data-v="{name}"]')

    # ---- time ----
    def pump_until(self, js, max_ms=20000, step=100):
        """Advance the page's (fake) clock until the JS expression is truthy."""
        waited = 0
        while not self.page.evaluate(js):
            if waited >= max_ms:
                raise AssertionError(f"Timed out after {max_ms} ms of app time waiting for: {js}")
            self.page.clock.run_for(step)
            waited += step


@pytest.fixture
def context(browser, base_url):
    ctx = browser.new_context(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=2,
                              has_touch=True, permissions=["microphone"])
    ctx.add_init_script(INIT_JS)
    yield ctx
    ctx.close()


@pytest.fixture
def page(context, base_url):
    pg = context.new_page()
    problems = []

    # Recorded audio is optional: the app probes audio/<file>.mp3 and falls back to the
    # phone voice on 404, which the browser logs. That 404 is expected, not a problem.
    missing_audio = set()
    pg.on("response", lambda r: missing_audio.add(r.url) if ("/audio/" in r.url and r.url.endswith(".mp3") and r.status == 404) else None)

    def on_console(msg):
        if msg.type == "error":
            if "404" in msg.text and missing_audio:
                return
            problems.append(f"console.error: {msg.text}")

    def on_request(req):
        u = req.url
        if not (u.startswith(base_url) or u.startswith("data:") or u.startswith("blob:")):
            problems.append(f"external request: {u}")

    pg.on("console", on_console)
    pg.on("pageerror", lambda e: problems.append(f"uncaught exception: {e}"))
    pg.on("request", on_request)
    pg.problems = problems
    yield pg
    assert not problems, "Page reported problems:\n" + "\n".join(problems)


@pytest.fixture
def app(page, base_url, people):
    return App(page, base_url, people)
