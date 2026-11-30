"""Reusable user journeys used by several test modules."""
import re


def said(text):
    """What speak() actually sends: the app strips the ___ name gaps."""
    return re.sub(r"_+", "", text)

from people_data import core, form, meaning, pkey


def seed_until(people, index, gender="m", lang="en", **extra):
    """State where every person before `index` is done, so PEOPLE[index] is next."""
    # finishing a visit marks the phrases it taught as learned
    learned = {pkey(p, i): 1 for p in people[:index] for i in core(p)}
    state = {"setup": {"lang": lang, "gender": gender}, "learned": learned, "review": {},
             "done": {p["id"]: 1 for p in people[:index]}, "stars": {}, "best": None, "days": [], "v": 3}
    state.update(extra)
    return state


def learn_all(app, person, female, verdicts=None, indices=None, action="learn"):
    """On the visit intro screen: tap Learn, then step through the phrases taught
    (by default the conversation's phrases), checking counter, text, pronunciation and
    auto-play. verdicts[phraseIndex] = 'gotit' | 'notyet'."""
    pg = app.page
    pg.click(f'#v-visit [data-a="{action}"]')
    idx = core(person) if indices is None else indices
    n = len(idx)
    for k, i in enumerate(idx):
        ph = person["phrases"][i]
        f = form(ph, female)
        pg.wait_for_selector(f'#v-visit .top .small:text-is("{k + 1} / {n}")')
        assert pg.inner_text("#v-visit .phrase .mr") == f[0], f"{person['id']} phrase {k}: wrong Marathi shown"
        assert pg.inner_text("#v-visit .phrase .ro") == f[1], f"{person['id']} phrase {k}: wrong pronunciation"
        assert app.spoken()[-1] == said(f[0]), f"{person['id']} phrase {k}: phrase was not auto-played"
        if len(ph) > 4 and ph[4]:
            assert ph[4] in pg.inner_text("#v-visit"), f"{person['id']} phrase {k}: tip not shown"
        v = (verdicts or {}).get(i, "gotit")
        pg.click(f'#v-visit [data-a="{v}"]')
        if v == "notyet":
            # "Not yet" replays slowly and stays on the phrase; then the learner moves on
            assert pg.inner_text("#v-visit .phrase .mr") == f[0]
            assert app.spoken()[-1] == said(f[0])
            pg.click('#v-visit [data-a="moveon"]')
    if action == "learn" and indices is None:
        pg.wait_for_selector("#chat")


def _means(m):
    return f"That means “{m}”" + (" " if m[-1:] in "?.!" else ". ")


def complete_talk(app, person, female, wrong_first=True):
    """Play the conversation to the end. For each 'you' step optionally answer wrong
    first (checking the hint and the 'Answer:' reveal), then answer right."""
    pg, talk = app.page, person["talk"]
    them_n = you_n = note_n = 0
    for t, step in enumerate(talk):
        if "them" in step:
            them_n += 1
            app.pump_until(f"document.querySelectorAll('#chat .msg.them').length >= {them_n}")
            assert pg.locator("#chat .msg.them .mr").nth(them_n - 1).inner_text() == step["them"][0]
        elif "note" in step:
            note_n += 1
            app.pump_until(f"document.querySelectorAll('#chat .note').length >= {note_n}")
        elif "you" in step:
            you = step["you"]
            app.pump_until(f"document.querySelectorAll('#sheet .choice').length === {len(you)}")
            shown = sorted(int(x) for x in pg.eval_on_selector_all("#sheet .choice", "els => els.map(e => e.dataset.ix)"))
            assert shown == sorted(you), f"{person['id']} talk[{t}]: options {shown} != {sorted(you)}"
            for ix in you:  # each option shows the learner's own form
                btn = pg.locator(f'#sheet .choice[data-ix="{ix}"]')
                assert btn.locator(".mr").inner_text() == form(person["phrases"][ix], female)[0]
            if wrong_first:
                pg.click('#sheet [data-a="hint"]')
                assert pg.inner_text("#hintTxt") == step["hint"]
                wrong = [ix for ix in you if ix != you[0]]
                pg.click(f'#sheet .choice[data-ix="{wrong[0]}"]')
                assert "wrong" in pg.get_attribute(f'#sheet .choice[data-ix="{wrong[0]}"]', "class")
                hi = app.state()["setup"]["lang"] == "hi"
                said_w0 = _means(meaning(person["phrases"][wrong[0]], hi))
                assert pg.inner_text("#hintTxt") == said_w0 + step["hint"]
                assert app.state()["review"].get(pkey(person, you[0])) == 1, "wrong answer must mark the phrase for review"
                if len(wrong) > 1:
                    pg.click(f'#sheet .choice[data-ix="{wrong[1]}"]')
                    said_w1 = _means(meaning(person["phrases"][wrong[1]], hi))
                    assert pg.inner_text("#hintTxt") == said_w1 + "Answer: " + form(person["phrases"][you[0]], female)[0]
            pg.click(f'#sheet .choice[data-ix="{you[0]}"]')
            you_n += 1
            app.pump_until(f"document.querySelectorAll('#chat .msg.you').length >= {you_n}")
            assert pg.locator("#chat .msg.you .mr").nth(you_n - 1).inner_text() == form(person["phrases"][you[0]], female)[0]
    app.pump_until("!!document.querySelector('#sheet [data-a=\"finish\"]')")
