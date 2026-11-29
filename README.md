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

## Adding or editing phrases

All lesson content is the `TOPICS` array near the top of the `<script>` in `index.html`. Each phrase is:

```
['Marathi (Devanagari)', 'easy pronunciation', 'English meaning', 'Hindi meaning', 'optional tip']
```

## Deploying

GitHub Pages serves the `main` branch. Any change pushed to `main` is live in 1–2 minutes, and installed apps pick it up on next launch.
