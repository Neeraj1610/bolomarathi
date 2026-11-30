# Instructions for Claude working on this repo

## Project
Pontalk (prototype, first course: Marathi): offline PWA teaching everyday spoken Marathi to Hindi/English speakers in Pune and Mumbai. Packaged for Google Play via PWABuilder (Trusted Web Activity). Owner: Neeraj (works mostly from mobile).

## Status
Validation prototype. Neeraj is using it himself (installed from GitHub Pages via "Add to Home Screen") to decide if the product is worth pursuing. No domain, trademark or Play Store spend until then. "Pontalk" is the working name and may change.

## Rules
- Keep the app a single self-contained `index.html` (inline CSS and JS). No frameworks, no build step, no external scripts or fonts: it must work offline.
- Every phrase needs all four fields: Marathi (Devanagari), easy pronunciation (simple Roman: आ = aa; ई/ऊ inside a word = ee/oo, at the end single (mi, naahi); झ = z (maaza, zaala); ळ = capital L (naL, poLi); English words keep their spelling with a hyphen before the Marathi ending: station-laa), English, Hindi. Use the respectful तुम्ही form. Show male/female variants in the tip where the verb changes.
- Flag any phrase you are not fully sure of so a native speaker can review it.
- Audio is the device's Web Speech API (mr-IN, falling back to hi-IN). Don't add recorded native audio without asking.
- The learner's own recordings (record-and-compare) stay in memory only: never save, upload or send them. No online speech recognition (it would send audio to a server).
- Progress and audio are keyed by a hash of each phrase's Marathi text (`pkey`, `hid`), not by position. Reordering is safe; editing a phrase's Marathi gives it a fresh key (its progress and recording start over). Never rename a person `id`.
- A first visit teaches only the phrases that are correct answers in that person's `talk`; the others are "more phrases". Each person has `real:[phraseIndex, lead-in]` for the "try it for real" line, and the index must be a talk answer.
- Bump `APP_VERSION` in `index.html` together with `CACHE` in `sw.js` (a test checks they match).
- V2 structure: content is the `PEOPLE` array. Each person = a place in the learner's neighbourhood, a set of phrases, and a short goal-driven conversation (`talk`) whose `you` steps list phrase indices with the correct one FIRST (the app shuffles them). Optional female form is the 6th phrase field.
- The Baloo 2 font (SIL OFL) is embedded as base64 in `index.html` so the app works offline. Character portraits are simple SVG placeholders until real illustrations exist.
- No analytics, ads, tracking or network calls: the privacy policy and Play Store data-safety form say the app collects no data. If that ever changes, update `privacy.html` in the same commit.
- When you change cached files, bump `CACHE` in `sw.js` (pt-v2 → pt-v3, and so on) so installed apps update.
- Test on a 390px-wide viewport before committing. Keep the colour palette: peacock green #0F5257, marigold #F2A541, off-white #FAF7F2.
- Write clear commit messages. Work on a branch and open a pull request for anything bigger than a content tweak.
