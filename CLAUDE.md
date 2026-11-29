# Instructions for Claude working on this repo

## Project
Bola Marathi: offline PWA teaching everyday spoken Marathi to Hindi/English speakers in Pune and Mumbai. Packaged for Google Play via PWABuilder (Trusted Web Activity). Owner: Neeraj (works mostly from mobile).

## Rules
- Keep the app a single self-contained `index.html` (inline CSS and JS). No frameworks, no build step, no external scripts or fonts: it must work offline.
- Every phrase needs all four fields: Marathi (Devanagari), easy pronunciation (simple Roman, long vowels doubled: "aahe", "naahi"), English, Hindi. Use the respectful तुम्ही form. Show male/female variants in the tip where the verb changes.
- Flag any phrase you are not fully sure of so a native speaker can review it.
- Audio is the device's Web Speech API (mr-IN, falling back to hi-IN). Don't add recorded audio without asking.
- No analytics, ads, tracking or network calls: the privacy policy and Play Store data-safety form say the app collects no data. If that ever changes, update `privacy.html` in the same commit.
- When you change cached files, bump `CACHE` in `sw.js` (bm-v1 → bm-v2) so installed apps update.
- Test on a 390px-wide viewport before committing. Keep the colour palette: peacock green #0F5257, marigold #F2A541, off-white #FAF7F2.
- Write clear commit messages. Work on a branch and open a pull request for anything bigger than a content tweak.
