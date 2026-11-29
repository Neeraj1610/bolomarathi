# Pontalk

Working name for a language-learning app. First course: an offline Android app (PWA) that teaches everyday spoken Marathi to Hindi and English speakers: phrases with audio, easy pronunciation, English and Hindi meanings, and practice quizzes.

**Live site:** https://neeraj1610.github.io/bolomarathi/

## What's in this repo

| Path | What it is |
|---|---|
| `index.html` | The whole app: lesson content, UI, quiz and progress logic |
| `privacy.html` | Privacy policy (linked from the Play Store listing) |
| `manifest.webmanifest`, `sw.js` | Installable app + offline support |
| `icons/` | App icons |
| `store/` | Play Store feature graphic and screenshots (not served by the app) |
| `PUBLISHING-GUIDE.md` | Step-by-step: GitHub Pages → PWABuilder → Google Play |

## How the app works (V2: "Your Pune")

The learner's neighbourhood is the course. Each person (Anna at the chai tapri, Joshi aunty next door, Raju at the gate, Shinde kaka's kirana shop, Sunanda mavshi's sabzi stall, Ganesh kaka the auto driver, Snehal in the office canteen, Dr. Kulkarni's clinic) unlocks in order:

1. **Learn** each phrase: listen, slow, record yourself and compare (recording stays on the phone).
2. **Talk** to the person in a short conversation with a real goal (e.g. insist on the meter).
3. **Unlock**: "You can now talk to ___". Stars for saying it in real life.

Practice = quick review quiz (phrases you struggled with come first) and a phrasebook.

## Adding or editing content

All content is the `PEOPLE` array near the top of the `<script>` in `index.html`. Each phrase is:

```
['Marathi (Devanagari)', 'easy pronunciation', 'English meaning', 'Hindi meaning', 'optional tip', ['female form', 'pronunciation'] (optional)]
```

**Needs native-speaker review:** every phrase, and especially the characters' conversation lines (`them`), which were written for V2.

## Deploying

GitHub Pages serves the `main` branch. Any change pushed to `main` is live in 1–2 minutes, and installed apps pick it up on next launch.
