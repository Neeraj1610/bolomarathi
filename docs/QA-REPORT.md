# Pontalk QA report

Branch `overnight-qa`, based on `main` at 259e232. Date: 29 Nov 2026.
Scope: `index.html` (V2 "Your Pune"), `sw.js`, `manifest.webmanifest`. The app was tested in headless Chromium 158 through Playwright for Python. Real TTS voices, iOS Safari and the Play Store TWA wrapper were **not** tested (see "Limits").

## 1. Summary

| | |
|---|---|
| Automated tests | **73**, all passing after fixes (106 s locally) |
| Before fixes | 4 failed: 2 were real app bugs (B1, B2), 2 were new a11y checks (B3) |
| Bugs fixed in this branch | 6 (2 Major, 3 Minor, 1 Trivial) |
| Bugs left open | 9 (none blocking; 1 Medium a11y) |
| Console errors / uncaught exceptions | 0 over the whole suite (every test fails on any) |
| Network calls to other hosts | 0 (every test fails on any) |
| Horizontal overflow at 360 / 390 / 430 px | none, on every screen, every phrase and every conversation |

## 2. How to run

```
pip install -r tests/requirements.txt
python -m playwright install chromium
python3 tests/run_all.py            # whole suite; extra args go to pytest, e.g. -k quiz
python3 tests/audit.py              # prints the contrast / tap-target / lang / perf numbers used below
```

`run_all.py` starts a static http server on a free localhost port, runs pytest against it and writes `tests/results.xml`. Chromium runs with `--use-fake-ui-for-media-stream --use-fake-device-for-media-stream --autoplay-policy=no-user-gesture-required`.

CI: `.github/workflows/tests.yml` runs the suite on every push and pull request (Ubuntu, Python 3.12, Node 20, Playwright Chromium, Noto Devanagari font). **It could not be run from here**; check the first Actions run after pushing.

### Design notes

* **Content is read, never exposed.** `PEOPLE` is block-scoped in the page script. `tests/people_data.py` takes the array literal out of `index.html` (bracket-matching that skips strings and comments) and evaluates it in Node (or a blank Chromium page if Node is missing). The app is not changed to expose it. One test cross-checks the extractor against what the app renders (people count on Home).
* **Nothing is hard-coded.** Per-person tests are generated from `PEOPLE` at collection time (`test_visit_end_to_end[anna-m]`, `[anna-f]`, … ). Adding a ninth person adds two tests automatically.
* **Speech is recorded, not played.** `speechSynthesis.speak` is replaced in the test browser by a recorder, so tests check *what* the app tried to say (e.g. the phrase auto-plays; "Hear again" repeats the last line; nothing is said after leaving a visit) without depending on installed voices.
* **Fast conversations.** Conversation tests use Playwright's fake clock, so a conversation with 4 s pauses runs in well under a second and is deterministic.
* **Global guards.** The `page` fixture fails a test on any `console.error`, uncaught exception, or request to anything other than the local server.

## 3. Coverage

| Module | Tests | What it covers |
|---|---|---|
| `test_data_integrity.py` | 10 | `PEOPLE` found; unique, slug-safe ids; required person fields; every phrase has 4 non-empty fields (Devanagari Marathi and Hindi, Roman pronunciation), valid tip and female form; every talk step is exactly one of them/you/note; every `you` index is a valid, non-duplicate phrase index with ≥2 options and a hint; options in a step look different for both genders; portrait fields valid; quiz texts unique across people (warning only); extractor matches the app |
| `test_visit.py` | 20 | **Each person × each gender (16)**: Home hero offers the right person; intro text; no "skip" for new people; learn every phrase (counter, Marathi, pronunciation, tip, auto-play); conversation: options match `you`, each shown in the learner's form, Hint button, a wrong answer shakes, shows the hint and marks the phrase for review, a second wrong answer reveals "Answer: …", right answer appears as your message; Finish; done screen; next person unlocked, all later people still locked. Plus: "Not yet" marks review and Finish doesn't override it; "Hear again"; **closing mid-conversation stops it (B1)**; **visit works without Web Speech (B2)** |
| `test_setup_and_navigation.py` | 11 | First run shows setup with no tabs; Hindi default, no gender preselected; Go without gender shows the message and saves nothing; choices saved and first person opens; `aria-pressed` (B3); every phrase of every person in the male and female form; Hindi vs English meanings; locked people on the map (aria-disabled, toast, no navigation) and People grid (not buttons); tabs switch views and are hidden on visit and quiz |
| `test_progress.py` | 9 | Star: button, toast, disabled, saved, ★ on map and grid; display caps at 5; streak: 3 consecutive days, still alive the day after, broken by a gap, extended by activity today (fixed clock); progress persists across reload (settings, learned, review, practice counts); corrupt storage falls back to setup; old partial state loads |
| `test_quiz.py` | 6 | Practice locked below 4 phrases; full quiz in en/m and hi/f: 10 questions, 4 options, exactly one correct, phrases due for review asked first, no repeats, right/wrong feedback, second tap ignored, score, `best`, review/learned marking; best score never goes down; short quiz with fewer than 10 phrases does not set best; listening question replays |
| `test_recording.py` | 5 | Record → stop → play: plays the **whole** take (≥ recorded length, never paused early), blob URL only, mic tracks stopped; one audio element reused for replays; take discarded and URL revoked on next phrase; closing while recording releases the mic; mic permission denied shows the message |
| `test_layout.py` | 5 | No page overflow and no text off-screen (including text clipped inside `overflow:hidden`) at 360, 390, 430 px on setup, home, people, practice (all "basics" open), quiz question/feedback/result, visit intro, learn, conversation, done. At 360 px, both genders, Hindi meanings: every phrase screen, every conversation (with hints showing) and every done screen |
| `test_offline_and_privacy.py` | 7 | Every precached file exists; versioned cache name; real `sw.js` installs, precaches all assets, and the app loads and works **offline** after one visit (including `privacy.html` and the offline fallback for unknown URLs); font embedded, no external URLs or fetch/XHR/beacon in the app; no requests during a session beyond the app's own files; page metadata (zoom allowed, manifest maskable icon) |

## 4. Bugs

Severity: Major = a user gets stuck or the app misbehaves noticeably; Medium = a group of users is affected; Minor = small, standards gap; Trivial = cosmetic.

### Fixed in this branch

**B1 · Major · The conversation keeps going after you leave it**
Repro: open any person → Learn the phrases → in the conversation tap the right answer → tap ✕ within about a second. You are back on Home, but the character's next line is spoken anyway, and the conversation keeps running (and speaking) in the hidden screen until it ends.
Cause: `closeVisit()` did not end the visit (`V` stayed set and `step` stayed `'talk'`), and the timer after a right answer called `runTalk` without checking the visit was still open.
Fix: `closeVisit()` sets `V=null`; the post-answer timer checks `V===my&&V.step==='talk'` like the other conversation timer already did. Test: `test_closing_visit_stops_the_conversation` (failed before, passes now).

**B2 · Major (on affected devices) · ✕ and Record crash where the browser has no Web Speech API**
Repro: in a browser or WebView without `speechSynthesis`, open a person → Learn → tap ✕. Nothing happens; console: `ReferenceError: speechSynthesis is not defined`. The learner is stuck on the visit screen. Same for the Record button.
Cause: bare `speechSynthesis&&…` throws when the global doesn't exist (`speak()` itself already guarded correctly).
Fix: `window.speechSynthesis&&speechSynthesis.cancel()` in `closeVisit()` and in the visit's record handler. Test: `test_visit_works_without_speech_synthesis`.

**B3 · Minor · Setup choices only shown by colour**
Screen readers could not tell which language / gender was selected. Fix: `renderSetup()` sets `aria-pressed` on the options.

**B4 · Minor · "Marathi basics" rows were 32 px tall**
Below the 44 px touch-target guideline. Fix: `min-height:44px` on the `summary` (screenshot-checked at 390 px).

**B5 · Minor · Star colour failed contrast**
`#B26A00` on white was 4.24:1 for 12 px text. Changed to `#995B00` (5.45:1); same amber hue. Not a palette colour.

**B6 · Trivial · Hindi label in setup not marked as Hindi**
`<span lang="hi">हिंदी</span>` so screen readers switch voice.

`sw.js` CACHE bumped `pt-v6 → pt-v7` so installed apps pick up the fixes.

### Open (not fixed: owned by other agents, touch the brand palette, or need a product decision)

**O1 · Medium (a11y) · Hindi text isn't marked `lang="hi"`**
Marathi has `lang="mr"` almost everywhere, but Hindi meanings (learn card, phrasebook, quiz options and feedback, chat subtitles) are inside `lang="en"` elements, often in one mixed string such as `नमस्ते · Hello`. A screen reader reads them with an English voice. Fix needs the strings split into spans in the templates (`meaning()`, `addMsg()`, phrasebook, quiz). Not done: it touches the same templates other agents are editing. `tests/audit.py` lists every affected string.

**O2 · Minor (contrast) · Marigold text on peacock green is 4.33:1**
Needs 4.5:1 below "large text" size. It's used for the pronunciation line on the learn card (18 px, weight 600), the hero label "START HERE / NEXT" (12 px) and the "I said it in real life" button (18 px). Options: a lighter marigold just for text on green, e.g. `#F5B25A` (4.82:1) or `#F6B865` (5.06:1), or make the pronunciation 19 px bold (counts as large text, so 3:1 is enough). This is a brand-palette decision, so I left it for Neeraj.

**O3 · Minor (contrast) · Locked person role text is 4.25:1**
Muted `#5E716F` on sand `#F1E8D8` at 11 px (People tab, locked cards). `#55625F` gives 5.24:1.

**O4 · Minor (contrast, non-text) · Low-contrast progress bar and option borders**
The progress bar (marigold on `#E9E2D6`) is 1.59:1 and the option/card borders are 1.23:1 against the page. WCAG 1.4.11 asks for 3:1. Impact is small: the step counter "3 / 9" gives the same information, and the options have a fill colour too.

**O5 · Minor · Some tap targets are under 44×44 px**
"Slow" is 62×40, phrasebook play buttons are 40×40, and "Test audio" is 42 px high. All pass WCAG 2.2 AA (24 px) but miss Apple's 44 pt and Android's 48 dp. They're set by inline styles in templates other agents are editing, so I left them. The "Privacy policy" link is inline text, which is exempt.

**O6 · Minor · Possible mic left open if a visit is closed while the permission prompt is up**
`Rec.start()` awaits `getUserMedia`. If the visit is closed before it resolves, the stream starts after the visit is gone and nothing stops it. In Chrome the permission prompt blocks the page, so this is hard to hit, but a WebView with a non-modal prompt could. Also, tapping "Yes, got it" while recording stops the mic tracks but not the `MediaRecorder`. Not fixed because it's in the `Rec` code (audio agent).

**O7 · Low · Progress counter trusts stored ids**
`pplCount` and "N of M people" use `Object.keys(S.done).length`. If a person is ever removed or their `id` renamed, Home can show "9 / 8". Renaming an id also loses that person's progress and re-locks everyone after them, because unlocking is sequential. Rule for content edits: never rename or reorder existing ids. Code fix: count `PEOPLE.filter(p=>S.done[p.id])`.

**O8 · Trivial · Done screen "next:" label on a revisit**
After replaying a person you've already done, the button says "Back to my Pune · next: X" with X = the following person, even if X is also done.

**O9 · Product note · Opening a visit counts as a streak day**
`markDay()` runs when a visit or quiz *opens*, so tapping a person and closing immediately keeps the streak. This may be intended (low friction). Flagging it in case the streak is meant to mean "practised".

## 5. Accessibility audit

### Colour contrast (WCAG 2.2, computed from the actual CSS colours)

| Pair | Ratio | Needed | Result |
|---|---|---|---|
| Ink `#16302F` on page `#FBF6EE` | 13.03 | 4.5 | Pass |
| Muted `#5E716F` on page (tabs, labels, 12 px bold) | 4.80 | 4.5 | Pass |
| Muted on white card | 5.16 | 4.5 | Pass |
| Muted on sand `#F1E8D8` (locked role, 11 px) | 4.25 | 4.5 | **Fail (O3)** |
| White on peacock green `#0F5257` | 8.88 | 4.5 | Pass |
| Marigold `#F2A541` on green (pronunciation, hero label, "real life" button) | 4.33 | 4.5 | **Fail (O2)** |
| Mint `#CFE3E3` on green | 6.66 | 4.5 | Pass |
| Mint on hero's decorative circle (teal 45 % over green = `#126067`) | 5.44 | 4.5 | Pass |
| Gold-ink `#2A1A00` on marigold (gold buttons) | 8.21 | 4.5 | Pass |
| White on teal chip `#16707A` (12 px) | 5.78 | 4.5 | Pass |
| Stars, was `#B26A00` on white | 4.24 | 4.5 | Fail → fixed (B5) |
| Stars, now `#995B00` on white | 5.45 | 4.5 | Pass |
| Hint `#7A4A00` on white | 7.48 | 4.5 | Pass |
| Note `#5C3A00` / tip `#3A2600` on gold-soft `#FDEBCB` | 8.70 / 12.30 | 4.5 | Pass |
| Selected option green on `#E6F0F0` | 7.65 | 4.5 | Pass |
| White on success `#1E7A4F` / error `#B3392F` | 5.31 / 5.93 | 4.5 | Pass |
| Toast white on ink | 14.02 | 4.5 | Pass |
| Progress bar marigold vs track `#E9E2D6` (non-text) | 1.59 | 3.0 | **Fail (O4)** |
| Option border `#EADFCC` vs page (non-text) | 1.23 | 3.0 | **Fail (O4)** |

Note: the palette's off-white is documented as `#FAF7F2`, but the app's page background is `#FBF6EE` (`--bg`). The manifest uses `#FAF7F2`. Contrast is the same either way.

### Tap targets (measured on every screen at 390 px)

All buttons are at least 44 px except: "Slow" 62×40, phrasebook ▶ 40×40, "Test audio" 350×42 (O5). The basics `summary` rows were 32 px and are fixed (B4). Map stops, choices, quiz options, tabs (58 px) and the record button (84 px) are all comfortably large.

### Labels and semantics

* 0 unlabelled buttons. Icon-only buttons have `aria-label` (Close, Back, Play, Record, Play your recording). Portraits are `role="img"` with the person's name, and decorative SVGs are `aria-hidden`.
* The toast is `role="status"`, so announcements are read out.
* Locked map stops use `aria-disabled="true"` but stay tappable, so the "Meet X first" toast still works. Good.
* Setup selection is now exposed (B3).
* Gaps: phrasebook ▶ buttons are all labelled just "Play" (better: "Play नमस्कार"); tabs have no `aria-current`; the quiz result isn't announced (focus doesn't move to it). All Minor.
* Pinch-zoom is allowed (no `user-scalable=no`), and `prefers-reduced-motion` turns off the pulse and shake animations. Good.

### Language attributes

`<html lang="en">`. Marathi text has `lang="mr"` on the learn card, chat bubbles, choices, quiz Marathi and phrasebook headwords. Hindi has no `lang="hi"` anywhere except the setup label, now fixed (O1, B6). Basics text with inline Devanagari examples (`Use तुम्ही (tumhi)…`) is also unmarked. That's acceptable for single words but worth spans.

## 6. Offline / service worker

* `sw.js` precaches `./`, `index.html`, `privacy.html`, the manifest and the 3 icons. All 7 return 200 (one 404 would make `addAll` fail and the SW never install).
* Tested with the real `sw.js` on localhost: it installs, the cache is named after `CACHE`, all assets are precached, and after going offline the app reloads and works (setup → first visit). `privacy.html` loads offline, and an unknown URL falls back to the app.
* The app registers the SW only on `https:`, which is correct for GitHub Pages. Locally the test registers it by hand.
* Strategy is cache-first with no revalidation. Installed apps update **only** when `CACHE` changes, so the CLAUDE.md "bump CACHE" rule is essential. The CI suite checks the name format but can't check that it was bumped.
* `activate` deletes old caches and `skipWaiting`/`clients.claim` are used, so the update takes effect on the next launch after the new SW installs.

## 7. Performance

* `index.html` is 178,785 bytes (108,991 gzipped). 63 % of it is the embedded Baloo 2 font (two unicode-range subsets: Devanagari 88 KB and Latin 26 KB of base64). The base64 compresses poorly; it's the right trade-off for offline-first.
* First render, local server, 390 px, median of 3: DOMContentLoaded ~45 ms, first contentful paint ~70 ms. With 4× CPU slowdown (a low-end Android phone): DCL ~185 ms, FCP ~205 ms. No render-blocking resources besides the page itself. Nothing to fix.
* Possible later win: subset the Devanagari font to the glyphs used. Not worth it now.

## 8. Limits of this run

* Chromium only. iOS Safari quirks the code works around (speech after `cancel()`, silent switch, `audioSession`) are not exercised.
* Speech is stubbed, so the suite doesn't verify that a Marathi or Hindi voice exists or sounds right. That needs a manual check on devices.
* Recording uses Chromium's fake microphone (a tone), which checks capture/stop/playback length, not quality.
* Content correctness (Marathi grammar and naturalness) is outside automated scope. Native-speaker review is still needed, as CLAUDE.md says.
* The GitHub Actions workflow is written but unverified.
