"""Settings change language and gender without losing progress; 'Send my progress' is opt-in."""
from flows import seed_until
from people_data import pkey


def test_switch_language_and_gender_keeps_progress(app, people):
    p = people[0]
    app.open(seed_until(people, 1, learned={pkey(p, 0): 1}, v=3))
    before = app.state()
    pg = app.page
    app.tab("practice")
    pg.click('#stLang .opt[data-v="hi"]')
    pg.click('#stGender .opt[data-v="f"]')
    st = app.state()
    assert st["setup"] == {"lang": "hi", "gender": "f"}
    assert st["learned"] == before["learned"] and st["done"] == before["done"]
    assert pg.get_attribute('#stLang .opt[data-v="hi"]', "aria-pressed") == "true"
    assert p["phrases"][0][3] in pg.inner_text("#phrasebook"), "phrasebook shows Hindi meanings after the switch"


def test_send_progress_is_editable_and_sends_nothing_by_itself(app, people):
    app.open(seed_until(people, 2, best=7, v=3))
    pg = app.page
    app.tab("practice")
    assert pg.is_hidden("#fbBox")
    pg.click("#fbOpen")
    note = pg.input_value("#fbText")
    assert f"People met: 2 of {len(people)}" in note and "Best review: 7/10" in note
    pg.fill("#fbText", "hello from a test")
    assert pg.get_attribute("#fbWa", "href") == "https://wa.me/?text=hello%20from%20a%20test"
    assert "body=hello%20from%20a%20test" in pg.get_attribute("#fbMail", "href")
