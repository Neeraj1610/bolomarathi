"""No horizontal overflow on common phone widths, on every screen.
Checks both page scroll width and that no text runs off-screen (which would be
hidden by overflow:hidden containers and not show up as scroll)."""
import pytest

from flows import complete_talk, seed_until
from people_data import core

WIDTHS = [360, 390, 430]

CHECK_JS = r"""() => {
  const de = document.documentElement, W = window.innerWidth, bad = [];
  if (de.scrollWidth > de.clientWidth) bad.push(`page scrollWidth ${de.scrollWidth} > ${de.clientWidth}`);
  for (const el of document.querySelectorAll('body *')) {
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own || !el.getClientRects().length) continue;
    const st = getComputedStyle(el); if (st.visibility === 'hidden' || st.opacity === '0') continue;
    const r = el.getBoundingClientRect();
    if (r.right > W + 0.5 || r.left < -0.5) bad.push(`${el.tagName.toLowerCase()}.${el.className} "${el.textContent.trim().slice(0, 30)}" ${Math.round(r.left)}..${Math.round(r.right)} of ${W}`);
    if (el.scrollWidth > el.clientWidth + 1 && ['hidden','clip'].includes(st.overflowX) && el.clientWidth) bad.push(`clipped text in ${el.tagName.toLowerCase()}.${el.className}`);
  }
  return bad;
}"""


def assert_fits(app, where):
    bad = app.page.evaluate(CHECK_JS)
    assert not bad, f"{where} @ {app.page.viewport_size['width']}px:\n" + "\n".join(bad[:10])


@pytest.mark.parametrize("width", WIDTHS)
def test_main_screens_fit(app, people, width):
    pg = app.page
    pg.set_viewport_size({"width": width, "height": 800})
    pg.clock.install()
    app.open()
    assert_fits(app, "setup")
    app.open(seed_until(people, 4))   # enough phrases for a full 10-question review
    assert_fits(app, "home")
    app.tab("people"); assert_fits(app, "people")
    app.tab("practice")
    pg.eval_on_selector_all("details.basics", "ds => ds.forEach(d => d.open = true)")
    pg.click("#audioCheck")
    assert_fits(app, "practice (all basics open)")
    pg.click("#startReview"); assert_fits(app, "quiz question")
    pg.locator("#qopts .qopt").first.click(); assert_fits(app, "quiz feedback")
    for _ in range(9):
        pg.click('#qnext [data-q="next"]'); pg.locator("#qopts .qopt").first.click()
    pg.click('#qnext [data-q="next"]'); assert_fits(app, "quiz result")
    pg.click('#v-quiz [data-q="home"]')
    app.tab("home")
    p = people[4] if len(people) > 4 else people[-1]
    pg.click("#heroGo"); assert_fits(app, "visit intro")
    pg.click('#v-visit [data-a="learn"]'); assert_fits(app, "learn")
    for _ in core(p):
        pg.click('#v-visit [data-a="gotit"]')
    complete_talk(app, p, False, wrong_first=True); assert_fits(app, "conversation")
    pg.click('#sheet [data-a="finish"]'); assert_fits(app, "done")


@pytest.mark.parametrize("gender", ["m", "f"])
def test_every_phrase_and_conversation_fits_at_360(app, people, gender):
    pg = app.page
    pg.set_viewport_size({"width": 360, "height": 740})
    pg.clock.install()
    app.open(seed_until(people, len(people), gender=gender, lang="hi"))
    for i, p in enumerate(people):
        app.tab("people")
        pg.click(f'#peopleGrid button.person[data-i="{i}"]')
        pg.click('#v-visit [data-a="learn"]')
        for k in range(len(p["phrases"])):
            assert_fits(app, f"{p['id']} phrase {k}")
            pg.click('#v-visit [data-a="gotit"]')
        assert_fits(app, f"{p['id']} intro after going over phrases")
        pg.click('#v-visit [data-a="talk"]')
        complete_talk(app, p, gender == "f", wrong_first=True)
        assert_fits(app, f"{p['id']} conversation")
        pg.click('#sheet [data-a="finish"]')
        assert_fits(app, f"{p['id']} done")
        pg.click('#v-visit [data-a="close"]')
    assert_fits(app, "home, all done")
