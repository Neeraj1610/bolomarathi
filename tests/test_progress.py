"""Stars, streak and persistence across reloads."""
import datetime as dt
import json

from flows import seed_until
from people_data import pkey

NOW = dt.datetime(2026, 11, 29, 10, 0, 0)


def day(offset):
    return (NOW + dt.timedelta(days=offset)).strftime("%Y-%m-%d")


def test_star_for_saying_it_in_real_life(app, people):
    p = people[0]
    app.page.clock.install()
    app.open(seed_until(people, 1))
    pg = app.page
    app.tab("people")
    pg.click('#peopleGrid button.person[data-i="0"]')
    pg.click('#v-visit [data-a="talk"]')   # done people can skip to the conversation
    from flows import complete_talk
    complete_talk(app, p, False, wrong_first=False)
    pg.click('#sheet [data-a="finish"]')
    real = pg.locator('#v-visit [data-a="real"]')
    real.click()
    assert app.toast_text() == f"Shabbaas! {p['name']} gets a star."
    assert real.is_disabled() and real.inner_text() == "★ Star added"
    assert app.state()["stars"][p["id"]] == 1
    pg.click('#v-visit [data-a="close"]')
    assert "★" in pg.locator("#map .stop").nth(0).inner_text()
    app.tab("people")
    assert pg.locator('#peopleGrid button.person[data-i="0"] .stars').inner_text() == "★"


def test_star_display_caps_at_five(app, people):
    app.open(seed_until(people, 1, stars={people[0]["id"]: 9}))
    app.tab("people")
    assert app.page.locator('#peopleGrid button.person[data-i="0"] .stars').inner_text() == "★" * 5


def _open_at(app, days):
    app.page.clock.set_fixed_time(NOW)
    st = seed_until(app.people, 1, days=days)
    app.open(st)
    return app.page.inner_text("#streakTxt")


def test_streak_counts_consecutive_days(app):
    assert _open_at(app, [day(-2), day(-1), day(0)]) == "3-day streak"


def test_streak_survives_until_end_of_today(app):
    # Practised yesterday but not yet today: the streak is still alive
    assert _open_at(app, [day(-3), day(-2), day(-1)]) == "3-day streak"


def test_streak_broken_by_missed_day(app):
    assert _open_at(app, [day(-4), day(-3), day(-2)]) == ""


def test_activity_extends_streak(app):
    _open_at(app, [day(-2), day(-1)])
    app.page.click("#heroGo")          # opening a visit counts as today's practice
    app.page.click('#v-visit [data-a="close"]')
    assert app.page.inner_text("#streakTxt") == "3-day streak"
    assert app.state()["days"][-1] == day(0)


def test_progress_persists_across_reload(app, people):
    p = people[0]
    app.open()
    pg = app.page
    pg.click('#setLang .opt[data-v="en"]')
    pg.click('#setGender .opt[data-v="f"]')
    pg.click("#setGo")
    pg.click('#v-visit [data-a="learn"]')
    pg.click('#v-visit [data-a="gotit"]')
    pg.click('#v-visit [data-a="notyet"]')
    pg.click('#v-visit [data-a="close"]')
    before = app.state()
    pg.reload()
    pg.wait_for_selector(".view.on")
    assert app.view() == "v-home", "returning learners go straight home, not to setup"
    assert app.state() == before
    assert before["setup"] == {"lang": "en", "gender": "f"}
    assert before["learned"] == {pkey(p, 0): 1} and before["review"] == {pkey(p, 1): 1}
    app.tab("practice")
    assert pg.inner_text("#pracSub") == f"{len(p['phrases'])} phrases from your people · 1 need practice"
    assert pg.locator("#phrasebook [data-say]").count() == len(p["phrases"])


def test_corrupt_storage_falls_back_to_setup(page, base_url):
    page.goto(base_url + "index.html")
    page.evaluate("localStorage.setItem('pontalk_v2', '{not json')")
    page.reload()
    assert page.evaluate("document.querySelector('.view.on').id") == "v-setup"


def test_old_partial_state_is_upgraded(app):
    """A saved state missing newer keys must not crash the app."""
    app.open({"setup": {"lang": "hi", "gender": "m"}})
    assert app.view() == "v-home"
    app.tab("people"); app.tab("practice"); app.tab("home")
