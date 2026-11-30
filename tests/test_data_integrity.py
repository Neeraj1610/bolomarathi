"""Content checks on the PEOPLE array (read from index.html, never exposed by the app)."""
import re
import warnings
from collections import Counter

import pytest

from people_data import extract_literal, INDEX

DEVANAGARI = re.compile(r"[ऀ-ॿ]")
REQUIRED_KEYS = ("id", "name", "role", "place", "goal", "look", "phrases", "talk")


def _nonempty(x):
    return isinstance(x, str) and x.strip() != ""


def test_people_array_is_found_and_not_empty(people):
    assert isinstance(people, list) and people, "PEOPLE must be a non-empty array"


def test_person_ids_unique(people):
    dupes = [k for k, n in Counter(p.get("id") for p in people).items() if n > 1]
    assert not dupes, f"Duplicate person ids: {dupes}"


def test_person_ids_safe_for_storage_keys(people):
    # Progress keys are `${id}:${hash}`: a ':' in an id would make keys ambiguous.
    bad = [p["id"] for p in people if not re.fullmatch(r"[a-z0-9_-]+", str(p.get("id")))]
    assert not bad, f"Person ids should be lowercase slugs: {bad}"


def test_person_has_required_fields(people):
    errors = []
    for p in people:
        for k in REQUIRED_KEYS:
            if k not in p:
                errors.append(f"{p.get('id')}: missing '{k}'")
        for k in ("id", "name", "role", "place", "goal"):
            if k in p and not _nonempty(p[k]):
                errors.append(f"{p.get('id')}: empty '{k}'")
        if not p.get("phrases"):
            errors.append(f"{p.get('id')}: no phrases")
        if not any("you" in s for s in p.get("talk", [])):
            errors.append(f"{p.get('id')}: conversation has no 'you' step")
        if not any("them" in s for s in p.get("talk", [])):
            errors.append(f"{p.get('id')}: conversation has no 'them' line (home hero needs one)")
    assert not errors, "\n".join(errors)


def test_every_phrase_has_four_nonempty_fields(people):
    errors = []
    for p in people:
        for i, ph in enumerate(p["phrases"]):
            where = f"{p['id']} phrase {i} {ph[:1]}"
            if not isinstance(ph, list) or len(ph) < 4:
                errors.append(f"{where}: fewer than 4 fields")
                continue
            for f, name in enumerate(("marathi", "pronunciation", "english", "hindi")):
                if not _nonempty(ph[f]):
                    errors.append(f"{where}: empty {name}")
            if not DEVANAGARI.search(ph[0]):
                errors.append(f"{where}: Marathi field has no Devanagari")
            if not DEVANAGARI.search(ph[3]):
                errors.append(f"{where}: Hindi field has no Devanagari")
            if DEVANAGARI.search(ph[1]):
                errors.append(f"{where}: pronunciation should be Roman, not Devanagari")
            if len(ph) > 4 and ph[4] is not None and not _nonempty(ph[4]):
                errors.append(f"{where}: tip must be a non-empty string or null")
            if len(ph) > 5 and ph[5] is not None:
                fem = ph[5]
                if not (isinstance(fem, list) and len(fem) >= 2 and _nonempty(fem[0]) and _nonempty(fem[1])):
                    errors.append(f"{where}: female form must be [marathi, pronunciation]")
            if len(ph) > 6:
                errors.append(f"{where}: unexpected extra fields")
    assert not errors, "\n".join(errors)


def test_conversation_lines_and_you_indices_valid(people):
    errors = []
    for p in people:
        n = len(p["phrases"])
        for t, step in enumerate(p["talk"]):
            where = f"{p['id']} talk[{t}]"
            kinds = [k for k in ("them", "you", "note") if k in step]
            if len(kinds) != 1:
                errors.append(f"{where}: must have exactly one of them/you/note, has {kinds}")
            if "them" in step:
                line = step["them"]
                if not (isinstance(line, list) and len(line) >= 4 and all(_nonempty(x) for x in line[:4])):
                    errors.append(f"{where}: 'them' needs 4 non-empty fields")
            if "note" in step and not _nonempty(step["note"]):
                errors.append(f"{where}: empty note")
            if "you" in step:
                you = step["you"]
                if not isinstance(you, list) or len(you) < 2:
                    errors.append(f"{where}: 'you' needs at least 2 options (correct first)")
                    continue
                for ix in you:
                    if not isinstance(ix, int) or isinstance(ix, bool) or not 0 <= ix < n:
                        errors.append(f"{where}: invalid phrase index {ix!r} (person has {n} phrases)")
                if len(set(map(str, you))) != len(you):
                    errors.append(f"{where}: duplicate option indices {you}")
                if not _nonempty(step.get("hint")):
                    errors.append(f"{where}: missing hint")
            if "rate" in step and not (isinstance(step["rate"], (int, float)) and 0.1 <= step["rate"] <= 2):
                errors.append(f"{where}: rate out of range")
    assert not errors, "\n".join(errors)


def test_choices_in_a_step_look_different(people):
    """Two options in one 'you' step with the same Marathi would make a step unwinnable by sight."""
    errors = []
    for p in people:
        for t, step in enumerate(p["talk"]):
            if "you" in step:
                for female in (False, True):
                    texts = [(p["phrases"][ix][5] if female and len(p["phrases"][ix]) > 5 and p["phrases"][ix][5]
                              else p["phrases"][ix])[0] for ix in step["you"] if isinstance(ix, int) and ix < len(p["phrases"])]
                    if len(set(texts)) != len(texts):
                        errors.append(f"{p['id']} talk[{t}] female={female}: identical options {texts}")
    assert not errors, "\n".join(errors)


def test_quiz_answers_unambiguous_across_people(people):
    """The quiz mixes phrases from all people. Duplicate Marathi or duplicate meanings
    could make two quiz options both 'correct'. Reported as a warning (content review)."""
    mr = Counter(ph[0] for p in people for ph in p["phrases"])
    en = Counter(ph[2] for p in people for ph in p["phrases"])
    dup = [f"Marathi '{k}' x{n}" for k, n in mr.items() if n > 1] + [f"English '{k}' x{n}" for k, n in en.items() if n > 1]
    if dup:
        warnings.warn("Duplicate quiz texts (review): " + "; ".join(dup))


def test_look_has_portrait_fields(people):
    errors = []
    for p in people:
        look = p.get("look", {})
        for k in ("bg", "skin", "hair", "style", "outfit"):
            if k not in look:
                errors.append(f"{p['id']}: look.{k} missing")
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(look.get("bg", ""))):
            errors.append(f"{p['id']}: look.bg must be a #RRGGBB colour")
        if look.get("style") not in ("short", "grey", "long", "bun", "cap"):
            errors.append(f"{p['id']}: unknown hair style {look.get('style')!r} (portrait would be bald)")
        if not isinstance(p.get("pitch"), (int, float)):
            errors.append(f"{p['id']}: pitch must be a number")
    assert not errors, "\n".join(errors)


def test_extractor_matches_what_the_app_renders(app, people):
    """Guard against the extractor drifting from the real app: the home screen total must match."""
    app.open({"setup": {"lang": "en", "gender": "m"}, "learned": {}, "review": {}, "done": {}, "stars": {}, "best": None, "days": []})
    assert app.page.inner_text("#pplTotal") == str(len(people))
    assert app.page.locator("#map .stop").count() == len(people)
    assert extract_literal(INDEX.read_text(encoding="utf-8")).startswith("[")


def test_real_life_line_points_at_a_taught_phrase(people):
    """The 'try it for real' phrase must be one the conversation actually practises."""
    for p in people:
        assert "real" in p, f"{p['id']}: missing real:[phraseIndex, lead-in]"
        i, lead = p["real"]
        taught = {s["you"][0] for s in p["talk"] if "you" in s}
        assert i in taught, f"{p['id']}: real phrase {i} is not a correct answer in the talk"
        assert lead and not lead.endswith((".", ",")), p["id"]
