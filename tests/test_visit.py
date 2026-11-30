"""Each person's visit end-to-end: learn every phrase, hold the conversation
(wrong answer shows the hint, then the right answer), finish, next person unlocks.
Parametrised over PEOPLE (read from the app) and both learner genders."""
import pytest

from flows import complete_talk, learn_all, said, seed_until
from people_data import core, form, pkey


@pytest.mark.parametrize("gender", ["m", "f"])
def test_visit_end_to_end(app, people, person_index, gender):
    p, female = people[person_index], gender == "f"
    app.page.clock.install()
    app.open(seed_until(people, person_index, gender=gender))
    pg = app.page

    # Home hero offers exactly this person
    assert app.view() == "v-home"
    assert p["name"] in pg.inner_text("#heroWrap")
    pg.click("#heroGo")

    # Intro
    assert app.view() == "v-visit" and not app.tabs_visible()
    intro = pg.inner_text("#v-visit")
    assert p["name"] in intro and p["goal"] in intro
    assert f"Learn {len(core(p))} phrases" in intro
    assert pg.locator('#v-visit [data-a="talk"]').count() == 0, "skip-to-conversation must only show for done people"

    learn_all(app, p, female)
    st = app.state()
    assert all(st["learned"].get(pkey(p, i)) == 1 for i in core(p))

    complete_talk(app, p, female, wrong_first=True)
    pg.click('#sheet [data-a="finish"]')

    # Done screen
    done = pg.inner_text("#v-visit")
    assert f"You can now talk to {p['name']}" in done
    assert f"{person_index + 1} of {len(people)} people" in done
    assert form(p["phrases"][p["real"][0]], female)[0] in done, "'Try it for real' should quote the person's real-life phrase"
    assert p["real"][1] in done
    st = app.state()
    assert st["done"].get(p["id"]) == 1
    nxt = people[person_index + 1] if person_index + 1 < len(people) else None
    if nxt:
        assert f"Next: meet {nxt['name']}" in done

    # Only what was taught is marked learned; the rest wait as "more phrases"
    extra = [i for i in range(len(p["phrases"])) if i not in core(p)]
    assert not any(pkey(p, i) in st["learned"] for i in extra)

    # Back home: this person done, and now everyone is open
    pg.click('#v-visit [data-a="close"]')
    assert app.view() == "v-home" and app.tabs_visible()
    assert pg.inner_text("#pplCount") == str(person_index + 1)
    stops = pg.locator("#map .stop")
    assert f"{p['name']} · done" in stops.nth(person_index).inner_text()
    if nxt:
        assert nxt["name"] in pg.inner_text("#heroWrap")
        for j in range(len(people)):
            assert stops.nth(j).get_attribute("aria-disabled") is None, f"{people[j]['id']} should be open"
    else:
        assert "You can talk to everyone" in pg.inner_text("#heroWrap")


def test_not_yet_marks_phrase_for_review(app, people):
    p = people[0]
    app.page.clock.install()
    app.open(seed_until(people, 0))
    app.page.click("#heroGo")
    first = core(p)[0]
    learn_all(app, p, False, verdicts={first: "notyet"})
    st = app.state()
    assert st["review"].get(pkey(p, first)) == 1
    assert pkey(p, first) not in st["learned"]
    # Finishing must not mark a review phrase as learned
    complete_talk(app, p, False, wrong_first=False)
    app.page.click('#sheet [data-a="finish"]')
    st = app.state()
    assert pkey(p, first) not in st["learned"] and st["review"].get(pkey(p, first)) == 1


def test_more_phrases_after_a_visit(app, people):
    p = people[0]
    extra = [i for i in range(len(p["phrases"])) if i not in core(p)]
    app.open(seed_until(people, 1))
    pg = app.page
    app.tab("people")
    pg.click('#peopleGrid button.person[data-i="0"]')
    assert f"Learn {len(extra)} more phrases" in pg.inner_text("#v-visit")
    learn_all(app, p, False, indices=extra, action="more")
    assert app.view() == "v-visit" and pg.locator('#v-visit [data-a="more"]').count() == 0
    assert app.toast_text() == "Nice. These phrases are now in your review."
    st = app.state()
    assert all(st["learned"].get(pkey(p, i)) == 1 for i in range(len(p["phrases"])))


def test_replay_repeats_last_line(app, people):
    p = people[0]
    app.page.clock.install()
    app.open(seed_until(people, 0, done={p["id"]: 1}))
    app.page.click('#tabs button[data-v="people"]')
    app.page.click('#peopleGrid button.person[data-i="0"]')
    app.page.click('#v-visit [data-a="talk"]')
    first_you = next(i for i, s in enumerate(p["talk"]) if "you" in s)
    last_them = next(s["them"][0] for s in reversed(p["talk"][:first_you]) if "them" in s)
    app.pump_until("document.querySelectorAll('#sheet .choice').length > 0")
    n = len(app.spoken())
    app.page.click('#sheet [data-a="replay"]')
    assert app.spoken()[n:] == [said(last_them)]


def test_closing_visit_stops_the_conversation(app, people):
    """Regression: leaving mid-conversation must not keep the conversation running
    (and speaking) in the hidden screen."""
    p = next(pp for pp in people if sum(1 for s in pp["talk"] if "them" in s) >= 2)
    i = people.index(p)
    app.page.clock.install()
    app.open(seed_until(people, i))
    app.page.click("#heroGo")
    app.page.click('#v-visit [data-a="learn"]')
    for _ in core(p):
        app.page.click('#v-visit [data-a="gotit"]')
    app.pump_until("document.querySelectorAll('#sheet .choice').length > 0")
    first_you = next(s for s in p["talk"] if "you" in s)
    app.page.click(f'#sheet .choice[data-ix="{first_you["you"][0]}"]')
    app.page.click('#v-visit [data-a="close"]')  # within the 900 ms before the next line
    assert app.view() == "v-home"
    n = len(app.spoken())
    app.page.clock.run_for(15000)
    assert app.spoken()[n:] == [], "the app kept talking after the visit was closed"
    assert app.page.locator("#chat .msg").count() <= 2 or app.view() == "v-home"


def test_visit_works_without_speech_synthesis(context, base_url, people):
    """Some WebViews have no speechSynthesis: the visit must still open and close."""
    context.add_init_script("delete Window.prototype.speechSynthesis; delete window.speechSynthesis;")
    pg = context.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(base_url + "index.html")
    assert pg.evaluate("!('speechSynthesis' in window)")
    pg.evaluate("localStorage.setItem('pontalk_v2', JSON.stringify({setup:{lang:'en',gender:'m'}}))")
    pg.reload()
    pg.click("#heroGo")
    pg.click('#v-visit [data-a="learn"]')
    pg.click('#v-visit [data-a="close"]')
    assert pg.evaluate("document.querySelector('.view.on').id") == "v-home"
    assert not errors, errors
