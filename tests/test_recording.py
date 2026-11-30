"""Record-and-compare: start, stop, play back the whole take, mic released,
nothing leaves the page. Uses Chromium's fake microphone."""
import time

from flows import seed_until

RECORD_SECONDS = 2.0


def _to_learn(app, people):
    app.open(seed_until(people, 0))
    app.page.click("#heroGo")
    app.page.click('#v-visit [data-a="learn"]')


def test_record_stop_and_play_full_length(app, people):
    _to_learn(app, people)
    pg = app.page
    assert pg.is_disabled('#v-visit [data-a="mine"]'), "nothing to play before recording"
    pg.click("#recBtn", force=True)  # pulsing while live
    pg.wait_for_selector("#recBtn.live")
    assert pg.inner_text("#recTxt") == "Recording… tap to stop"
    time.sleep(RECORD_SECONDS)
    pg.click("#recBtn", force=True)  # pulsing while live
    pg.wait_for_selector('#v-visit [data-a="mine"]:not([disabled])')
    assert pg.locator("#recBtn.live").count() == 0

    # microphone released as soon as recording stops
    assert pg.evaluate("window.__streams.length") == 1
    assert pg.evaluate("window.__streams.every(s => s.getTracks().every(t => t.readyState === 'ended'))")

    pg.click('#v-visit [data-a="mine"]')
    result = pg.evaluate("""() => new Promise((resolve) => {
        const a = window.__audios[window.__audios.length - 1];
        const t0 = performance.now();
        let paused = 0;
        a.addEventListener('pause', () => { if (!a.ended) paused++; });
        a.addEventListener('ended', () => resolve({played: a.currentTime, wall: (performance.now() - t0) / 1000, paused, src: a.src}));
        a.addEventListener('error', () => resolve({error: a.error && a.error.code}));
        setTimeout(() => resolve({timeout: true, played: a.currentTime}), 15000);
    })""")
    assert "error" not in result and not result.get("timeout"), result
    assert result["src"].startswith("blob:"), "recording must stay in memory as a blob"
    assert result["played"] >= RECORD_SECONDS - 0.6, f"playback cut short: {result}"
    assert result["paused"] == 0, f"playback paused before the end: {result}"


def test_replay_recording_twice(app, people):
    _to_learn(app, people)
    pg = app.page
    pg.click("#recBtn", force=True)  # pulsing while live; pg.wait_for_selector("#recBtn.live")
    time.sleep(1.0)
    pg.click("#recBtn", force=True)  # pulsing while live; pg.wait_for_selector('#v-visit [data-a="mine"]:not([disabled])')
    for _ in range(2):
        pg.click('#v-visit [data-a="mine"]')
        ok = pg.evaluate("""() => new Promise(r => { const a = window.__audios.at(-1);
            if (a.ended) return r(true); a.addEventListener('ended', () => r(true)); setTimeout(() => r(false), 8000); })""")
        assert ok
    assert pg.evaluate("window.__audios.length") == 1, "one audio element is reused"


def test_recording_discarded_on_next_phrase_and_close(app, people):
    _to_learn(app, people)
    pg = app.page
    pg.click("#recBtn", force=True)  # pulsing while live; pg.wait_for_selector("#recBtn.live")
    time.sleep(0.6)
    pg.click("#recBtn", force=True)  # pulsing while live; pg.wait_for_selector('#v-visit [data-a="mine"]:not([disabled])')
    url = pg.evaluate("window.__audios.length ? window.__audios.at(-1).src : null")
    pg.click('#v-visit [data-a="gotit"]')
    assert pg.is_disabled('#v-visit [data-a="mine"]'), "next phrase starts without the old take"
    # the old blob URL is revoked
    if url:
        revoked = pg.evaluate("u => fetch(u).then(() => false, () => true)", url)
        assert revoked


def test_close_while_recording_releases_mic(app, people):
    _to_learn(app, people)
    pg = app.page
    pg.click("#recBtn", force=True)  # pulsing while live; pg.wait_for_selector("#recBtn.live")
    time.sleep(0.5)
    pg.click('#v-visit [data-a="close"]')
    assert app.view() == "v-home"
    assert pg.evaluate("window.__streams.every(s => s.getTracks().every(t => t.readyState === 'ended'))")


def test_mic_permission_denied_shows_message(browser, base_url, people):
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script("navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('denied', 'NotAllowedError'));")
    pg = ctx.new_page()
    try:
        pg.goto(base_url + "index.html")
        pg.evaluate("localStorage.setItem('pontalk_v2', JSON.stringify({setup:{lang:'en',gender:'m'}}))")
        pg.reload()
        pg.click("#heroGo"); pg.click('#v-visit [data-a="learn"]')
        pg.wait_for_timeout(2000)  # let the phrase's auto-play (and any voice message) finish first
        pg.click("#recBtn", force=True)  # pulsing while live
        pg.wait_for_function("document.querySelector('#toast').textContent === 'Allow the microphone to record yourself, or just skip this step.'")
        assert pg.locator("#recBtn.live").count() == 0
    finally:
        ctx.close()


def test_closing_during_mic_prompt_leaves_mic_off(browser, base_url, people):
    """O6: the permission prompt answers after the visit closed: the mic must be switched off."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script("""
      window.__streams = [];
      navigator.mediaDevices.getUserMedia = () => new Promise(res => { window.__grant = () => {
        const ac = new AudioContext(); const d = ac.createMediaStreamDestination();
        const o = ac.createOscillator(); o.connect(d); o.start();
        window.__streams.push(d.stream); res(d.stream); }; });
    """)
    pg = ctx.new_page()
    try:
        pg.goto(base_url + "index.html")
        pg.evaluate("localStorage.setItem('pontalk_v2', JSON.stringify({setup:{lang:'en',gender:'m'}}))")
        pg.reload()
        pg.click("#heroGo"); pg.click('#v-visit [data-a="learn"]')
        pg.click("#recBtn", force=True)        # prompt is "open"
        pg.click('#v-visit [data-a="close"]')   # learner leaves before answering
        pg.evaluate("window.__grant()")         # ...then the prompt is accepted
        pg.wait_for_function("window.__streams.length === 1")
        time.sleep(0.2)
        assert pg.evaluate("window.__streams[0].getTracks().every(t => t.readyState === 'ended')")
    finally:
        ctx.close()
