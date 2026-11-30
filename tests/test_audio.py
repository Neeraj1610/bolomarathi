"""Recorded audio is optional and must never leave the learner waiting."""
import time

from flows import seed_until


def test_slow_audio_file_falls_back_to_phone_voice(app, people):
    pg = app.page
    pg.route("**/audio/*.mp3", lambda r: (time.sleep(4), r.fulfill(status=404)))
    app.open(seed_until(people, 1))
    pg.evaluate("window.__spoken.length = 0")
    # timed inside the page: the slow route handler blocks this Python thread
    pg.evaluate("""() => { window.__t0 = performance.now();
      const iv = setInterval(() => { if (window.__spoken.length) { window.__dt = performance.now() - window.__t0; clearInterval(iv); } }, 20);
      say('nobody-p-slow', 'नमस्कार', .9, 1); }""")
    pg.wait_for_function("window.__dt !== undefined", timeout=8000)
    assert pg.evaluate("window.__dt") < 2500
    assert app.spoken()[-1] == "नमस्कार"


def test_stale_audio_does_not_play_after_a_newer_tap(app, people):
    pg = app.page
    app.open(seed_until(people, 1))
    pg.evaluate("window.__spoken.length = 0")
    pg.evaluate("say('nobody-p-a', 'पहिला', .9, 1); say(null, 'दुसरा', .9, 1)")
    time.sleep(2.0)
    assert app.spoken() == ["दुसरा"], "an older tap's audio must not play after a newer one"
