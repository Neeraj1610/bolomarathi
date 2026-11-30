"""First-run setup, male/female forms, Hindi/English meanings, locks and tabs."""
import pytest

from flows import seed_until
from people_data import core, form, meaning


def test_first_run_shows_setup_without_tabs(app):
    app.open()
    assert app.view() == "v-setup"
    assert not app.tabs_visible()
    assert "sel" in app.page.get_attribute('#setLang .opt[data-v="hi"]', "class"), "Hindi is the default"
    assert app.page.locator("#setGender .opt.sel").count() == 0, "no gender is preselected"


def test_setup_requires_gender(app):
    app.open()
    app.page.click("#setGo")
    assert app.toast_text() == "Choose how you speak: a man or a woman."
    assert app.view() == "v-setup"
    st = app.state()
    assert st is None or st.get("setup") is None, "setup is not saved until it is complete"


@pytest.mark.parametrize("lang,gender", [("en", "f"), ("hi", "m")])
def test_setup_saves_choices_and_opens_first_person(app, people, lang, gender):
    app.open()
    pg = app.page
    pg.click(f'#setLang .opt[data-v="{lang}"]')
    pg.click(f'#setGender .opt[data-v="{gender}"]')
    assert pg.locator("#setLang .opt.sel").get_attribute("data-v") == lang
    assert pg.locator("#setGender .opt.sel").get_attribute("data-v") == gender
    # selection state is exposed to assistive tech, not only by colour
    assert pg.get_attribute(f'#setGender .opt[data-v="{gender}"]', "aria-pressed") == "true"
    pg.click("#setGo")
    assert app.state()["setup"] == {"lang": lang, "gender": gender}
    assert app.view() == "v-visit" and people[0]["name"] in pg.inner_text("#v-visit")


@pytest.mark.parametrize("gender", ["m", "f"])
def test_learn_screens_show_speaker_gender_forms(app, people, gender):
    """Every phrase of every person shows the male or female form as chosen."""
    female = gender == "f"
    app.open(seed_until(people, len(people), gender=gender))
    pg = app.page
    for i, p in enumerate(people):
        app.tab("people")
        pg.click(f'#peopleGrid button.person[data-i="{i}"]')
        pg.click('#v-visit [data-a="learn"]')
        for k, ph in enumerate(p["phrases"]):
            assert pg.inner_text("#v-visit .phrase .mr") == form(ph, female)[0], f"{p['id']} {k}"
            assert pg.inner_text("#v-visit .phrase .ro") == form(ph, female)[1], f"{p['id']} {k}"
            pg.click('#v-visit [data-a="gotit"]')
        pg.click('#v-visit [data-a="close"]')


def test_female_and_male_forms_differ_where_defined(people):
    """Sanity check that the content actually exercises gendered forms."""
    gendered = [ph for p in people for ph in p["phrases"] if len(ph) > 5 and ph[5] and ph[5][0] != ph[0]]
    assert gendered, "expected at least one phrase whose female form differs"


@pytest.mark.parametrize("lang", ["hi", "en"])
def test_meaning_language(app, people, lang):
    app.open(seed_until(people, 0, lang=lang))
    app.page.click("#heroGo")
    app.page.click('#v-visit [data-a="learn"]')
    ph = people[0]["phrases"][core(people[0])[0]]
    shown = app.page.inner_text("#v-visit .phrase .mean")
    assert meaning(ph, lang == "hi") in shown
    if lang == "en":
        assert ph[3] not in shown


def test_locked_people_cannot_be_opened(app, people):
    if len(people) < 2:
        pytest.skip("needs at least two people")
    app.open(seed_until(people, 0))
    pg = app.page
    stops = pg.locator("#map .stop")
    for j in range(1, len(people)):
        assert stops.nth(j).get_attribute("aria-disabled") == "true"
        assert "Locked" in stops.nth(j).inner_text()
    stops.nth(len(people) - 1).click(force=True)  # aria-disabled, but still tappable on a phone
    assert app.toast_text() == f"Meet {people[0]['name']} first. Then you can visit anyone."
    assert app.view() == "v-home"
    # People tab: locked people are not buttons and do nothing when tapped
    app.tab("people")
    assert pg.locator("#peopleGrid .person.locked").count() == len(people) - 1
    assert pg.locator("#peopleGrid button.person").count() == 1
    pg.locator("#peopleGrid .person.locked").last.click()
    assert app.view() == "v-people"


def test_after_the_first_person_anyone_can_be_visited(app, people):
    app.open(seed_until(people, 1))
    pg = app.page
    stops = pg.locator("#map .stop")
    for j in range(1, len(people)):
        assert stops.nth(j).get_attribute("aria-disabled") is None
        assert "Locked" not in stops.nth(j).inner_text()
    stops.nth(len(people) - 1).click()
    assert app.view() == "v-visit"
    assert people[-1]["name"] in pg.inner_text("#v-visit")
    pg.click('#v-visit [data-a="close"]')
    app.tab("people")
    assert pg.locator("#peopleGrid .person.locked").count() == 0


def test_tabs_switch_views_and_hide_on_visit_and_quiz(app, people):
    app.open(seed_until(people, 1))
    pg = app.page
    for name in ("people", "practice", "home"):
        app.tab(name)
        assert app.view() == f"v-{name}" and app.tabs_visible()
        assert pg.locator("#tabs button.on").get_attribute("data-v") == name
    pg.click("#heroGo")
    assert app.view() == "v-visit" and not app.tabs_visible()
    pg.click('#v-visit [data-a="close"]')
    assert app.tabs_visible()
    app.tab("practice")
    pg.click("#startReview")
    assert app.view() == "v-quiz" and not app.tabs_visible()
    pg.click('#v-quiz [data-q="close"]')
    assert app.view() == "v-practice" and app.tabs_visible()
