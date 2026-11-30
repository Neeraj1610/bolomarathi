"""Stable phrase keys: old index-based progress must survive the switch to hash keys."""


from flows import seed_until
from people_data import hid, pkey




def test_phrase_keys_unique_within_each_person(people):
    for p in people:
        keys = [pkey(p, i) for i in range(len(p["phrases"]))]
        assert len(keys) == len(set(keys)), f"{p['id']}: two phrases share a key {keys}"


def test_talk_lines_distinct_per_person(people):
    """Talk audio is named by a hash of the line, so two different lines must not collide."""
    for p in people:
        lines = {s["them"][0] for s in p["talk"] if "them" in s}
        assert len({hid(t) for t in lines}) == len(lines), p["id"]


def test_python_hash_matches_app(app, people):
    app.open(seed_until(people, 0))
    p = people[3]
    got = app.page.evaluate("t => hid(t)", p["phrases"][2][0])
    assert got == hid(p["phrases"][2][0])


def _old(people, index, **kw):
    """A state saved by a build before stable keys: no version, index keys only."""
    st = seed_until(people, index, **kw)
    st.pop("v")
    return st


def test_old_index_keys_are_migrated(app, people):
    p0, p1 = people[0], people[1]
    old = _old(people, 2,
                     learned={f"{p0['id']}:0": 1, f"{p0['id']}:2": 1, f"{p1['id']}:1": 1},
                     review={f"{p1['id']}:3": 1},
                     srs={f"{p0['id']}:2": [1, 0]})
    app.open(old)
    st = app.state()
    assert st["v"] == 3
    assert set(st["learned"]) == {pkey(p0, 0), pkey(p0, 2), pkey(p1, 1)}
    assert set(st["review"]) == {pkey(p1, 3)}
    assert pkey(p0, 2) in st["srs"]
    # a second load must not migrate again
    app.page.reload(); app.page.wait_for_selector(".view.on")
    assert app.state() == st


def test_new_keys_survive_reload(app, people):
    p = people[0]
    st = seed_until(people, 1, learned={pkey(p, 1): 1}, v=3)
    app.open(st)
    assert set(app.state()["learned"]) == {pkey(p, 1)}


def test_unknown_old_keys_dropped(app, people):
    app.open(_old(people, 1, learned={"nobody:0": 1, f"{people[0]['id']}:999": 1}))
    assert app.state()["learned"] == {}


def test_new_keys_without_version_are_kept(app, people):
    """A state or backup that already has hash keys but no version must not lose them."""
    p = people[0]
    app.open(_old(people, 1, learned={pkey(p, 2): 1}))
    assert set(app.state()["learned"]) == {pkey(p, 2)}
