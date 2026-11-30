"""Practice tab and the quick-review quiz: unlock rule, due-first ordering,
scoring, review marking and best score."""
import pytest

from flows import said, seed_until
from people_data import core, form, meaning, pkey


def met_phrases(people, done_ids):
    return [(p, i, p["phrases"][i]) for p in people if p["id"] in done_ids for i in core(p)]


def correct_option(app, met, female, lang):
    """Work out which option is right from what the question shows (or says)."""
    pg, hindi = app.page, lang == "hi"
    label = pg.inner_text("#v-quiz .card .label")
    opts = pg.locator("#qopts .qopt")
    texts = [opts.nth(n).inner_text() for n in range(opts.count())]
    if label == "HOW DO YOU SAY":
        prompt = pg.inner_text("#v-quiz .card .d")
        cands = [(p, i, ph) for p, i, ph in met if (ph[3] if hindi else ph[2]) == prompt]
        hits = [n for n in range(opts.count()) if opts.nth(n).locator(".mr").inner_text() in {form(ph, female)[0] for _, _, ph in cands}]
    else:
        if label == "WHAT DOES THIS MEAN?":
            mr = pg.inner_text("#v-quiz .card .d")
        else:
            assert label == "LISTEN AND CHOOSE"
            mr = app.spoken()[-1]   # the question auto-plays the phrase
        cands = [(p, i, ph) for p, i, ph in met if said(form(ph, female)[0]) == said(mr)]
        hits = [n for n, t in enumerate(texts) if t in {meaning(ph, hindi) for _, _, ph in cands}]
    assert len(hits) == 1, f"expected exactly one correct option, got {hits} for {label}: {texts}"
    keys = {pkey(p, i) for p, i, ph in cands}
    assert len(keys) == 1, f"ambiguous question, candidates {keys}"
    return hits[0], keys.pop()


def test_practice_locked_until_four_phrases(app, people):
    app.open(seed_until(people, 0))
    app.tab("practice")
    assert app.page.inner_text("#pracSub") == "Meet your first neighbour to unlock practice."
    assert app.page.is_disabled("#startReview")
    assert "Your phrases will appear here." in app.page.inner_text("#phrasebook")


@pytest.mark.parametrize("lang,gender", [("en", "m"), ("hi", "f")])
def test_quiz_scoring_and_review_marking(app, people, lang, gender):
    done = [p["id"] for p in people[:4]]
    met = met_phrases(people, done)
    assert len(met) >= 10, "content assumption: first four people give a full 10-question quiz"
    c0, c1 = core(people[0]), core(people[1])
    due = [pkey(people[0], c0[0]), pkey(people[1], c1[1]), pkey(people[0], c0[1])]
    app.open(seed_until(people, 4, lang=lang, gender=gender, review={k: 1 for k in due}))
    pg = app.page
    app.tab("practice")
    assert pg.inner_text("#pracSub") == f"{len(met)} phrases from your people · {len(due)} need practice"
    assert pg.locator("#phrasebook [data-say]").count() == len(met)
    pg.click("#startReview")
    assert app.view() == "v-quiz" and not app.tabs_visible()

    score, right, wrong, asked = 0, set(), set(), []
    n = 10
    for q in range(n):
        assert pg.inner_text("#v-quiz .top .small") == f"{q + 1} / {n}"
        assert pg.locator("#qopts .qopt").count() == 4
        idx, key = correct_option(app, met, gender == "f", lang)
        asked.append(key)
        answer_right = q % 2 == 0
        if answer_right:
            pick = idx
        else:
            pick = next(m for m in range(4) if m != idx)
        pg.locator("#qopts .qopt").nth(pick).click()
        assert "right" in pg.locator("#qopts .qopt").nth(idx).get_attribute("class")
        fb = pg.inner_text("#qnext")
        if answer_right:
            score += 1; right.add(key)
            assert "Correct!" in fb
        else:
            wrong.add(key)
            assert "Not quite" in fb
            assert "wrong" in pg.locator("#qopts .qopt").nth(pick).get_attribute("class")
        # a second tap after answering must not change the result
        pg.locator("#qopts .qopt").nth(idx).click()
        assert pg.locator("#qopts .qopt.right").count() == 1
        pg.click('#qnext [data-q="next"]')

    assert sorted(asked[:len(due)]) == sorted(due), "phrases marked for review must be asked first"
    assert len(set(asked)) == n, "no question repeats in one quiz"
    assert pg.inner_text("#v-quiz .d") == f"{score}/{n}"
    st = app.state()
    assert st["best"] == score
    for k in right:
        assert k not in st["review"] and st["learned"].get(k) == 1
    for k in wrong:
        assert st["review"].get(k) == 1
    pg.click('#v-quiz [data-q="home"]')
    assert app.view() == "v-practice"
    assert pg.inner_text("#bestTxt") == f"Best score: {score}/10"


def test_best_score_only_improves(app, people):
    app.open(seed_until(people, 4, best=10))
    pg = app.page
    app.tab("practice")
    pg.click("#startReview")
    for _ in range(10):
        pg.locator("#qopts .qopt").first.click()
        pg.click('#qnext [data-q="next"]')
    assert app.state()["best"] == 10


def test_short_quiz_when_few_phrases(app, people):
    """With fewer than 10 phrases met the quiz is shorter and does not set a best score."""
    p = people[0]
    learned = {pkey(p, i): 1 for i in range(len(p["phrases"]))}
    n = min(10, len(p["phrases"]))
    app.open(seed_until(people, 0, learned=learned))
    pg = app.page
    app.tab("practice")
    pg.click("#startReview")
    assert pg.inner_text("#v-quiz .top .small") == f"1 / {n}"
    for _ in range(n):
        pg.locator("#qopts .qopt").first.click()
        pg.click('#qnext [data-q="next"]')
    assert "/" + str(n) in pg.inner_text("#v-quiz .d")
    if n < 10:
        assert app.state()["best"] is None


def test_listen_question_has_replay(app, people):
    app.open(seed_until(people, 4))
    pg = app.page
    app.tab("practice")
    pg.click("#startReview")
    for _ in range(10):
        if pg.locator('#v-quiz [data-q="play"]').count():
            n = len(app.spoken())
            pg.click('#v-quiz [data-q="play"]')
            assert len(app.spoken()) == n + 1
            return
        pg.locator("#qopts .qopt").first.click()
        pg.click('#qnext [data-q="next"]')
    pytest.fail("no listening question in 10 questions")
