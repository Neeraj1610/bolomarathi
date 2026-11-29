# Bola Marathi — Publishing Guide

Estimated total time: about 1 hour of your effort, plus Google's mandatory 14-day closed test.

---

This guide assumes PayTest Kit already lives in your `Neeraj1610.github.io` repository. Bola Marathi gets its own repository and shares that site's verification file. (If Bola Marathi is your first app, follow the PayTest Kit guide's Steps 1–2 instead, using this folder.)

## Step 1 — Put the app online (free, about 10 minutes)

1. Before uploading, open `privacy.html` and replace both instances of `YOUR_EMAIL@example.com` with your contact email.
2. On GitHub, create a new **public** repository named `bolamarathi`.
3. Upload everything in this folder **except** the `store/` folder, this guide and `.nojekyll`: that is `index.html`, `privacy.html`, `manifest.webmanifest`, `sw.js` and the `icons/` folder.
4. Go to repository **Settings → Pages**, choose **Deploy from a branch**, branch `main`, folder `/ (root)`, then Save.
5. After 1–2 minutes the app is live at:
   `https://Neeraj1610.github.io/bolamarathi/`
6. Open that link on your phone and tap a speaker button to check the audio.

## Step 2 — Generate the Android app file (about 10 minutes)

1. Go to **pwabuilder.com** and enter the app URL from Step 1.
2. Click **Package for stores → Android → Generate package**, with these settings:
   - Package ID: `io.github.neeraj1610.bolamarathi` (lowercase only)
   - App name: `Bola Marathi`
   - Signing key: **Create new** (a separate key from PayTest Kit)
3. Download the zip. It contains the `.aab` file, the **signing key and its passwords** (back these up in two safe places; losing them means you can never update the app), and an `assetlinks.json`.
4. Android only reads the verification file from the root of your site, so it must go into your existing **`Neeraj1610.github.io`** repository, not the `bolamarathi` one. Open `.well-known/assetlinks.json` there. It is a list in square brackets `[ ... ]` holding PayTest Kit's entry. Add a comma after that entry and paste in the entry from Bola Marathi's `assetlinks.json` (the part between its outer square brackets). The result is one list with two entries.
5. **After your first upload to Play Console (Step 4):** Google re-signs the app with its own key. Go to **Play Console → Bola Marathi → Test and release → App integrity → App signing**, copy the Digital Asset Links entry shown there, and use it in place of the Bola Marathi entry you added. Otherwise the app shows a browser address bar when installed from the Play Store.

## Step 3 — Developer account

Use the same Google Play developer account as PayTest Kit. There is no new fee.

## Step 4 — Run the 12-tester closed test (14 days)

The 12-tester rule applies to each new app on a personal account, so Bola Marathi needs its own closed test. The same testers can join both apps.


1. In Play Console: **Create app** → name `Bola Marathi`, App, Free.
2. Go to **Testing → Closed testing → Create track**, upload the `.aab`, and add testers by email. Invite **15–20 people**, not exactly 12: you need at least 12 to stay opted in for 14 days in a row.
3. Send testers the opt-in link and ask them to install the app and open it a few times during the 14 days.
4. Message to send testers (copy-paste):

> Hi! I've built a small Android app called Bola Marathi that teaches everyday spoken Marathi. Google requires 12 testers for 14 days before it can go public. Could you help? 1) Open this link and tap "Become a tester": [OPT-IN LINK] 2) Install the app from Play Store 3) Open it a few times over the next two weeks and please don't uninstall it until I confirm. Thanks a lot!

5. After 14 days, go to **Dashboard → Apply for production** and answer Google's questions about your testing. Approval usually takes a few days.

## Step 5 — Complete the store listing (copy-paste)

**App name** (30 chars max)
```
Bola Marathi: Learn Marathi
```

**Short description** (80 chars max)
```
Speak everyday Marathi with audio, easy pronunciation and Hindi/English meanings
```

**Full description**
```
New to Pune, Mumbai or Maharashtra? Bola Marathi (बोला मराठी) teaches you the Marathi you actually need, one phrase at a time.

LEARN REAL EVERYDAY PHRASES
• 8 lessons, 80 phrases: greetings, introducing yourself, questions, numbers, shopping, autos and directions, food, and polite phrases
• Every phrase in Marathi script, easy pronunciation, English meaning and Hindi meaning
• Respectful forms by default, so you sound polite to elders, shopkeepers and neighbours
• Tips for male and female speakers where the words change

HEAR IT, SAY IT
• Tap to hear any phrase, or play it slowly to catch every sound

PRACTISE
• Quick 10-question quizzes: English to Marathi, Marathi to English, and listening
• Track phrases learned, your best score and your daily streak

BASICS MADE SIMPLE
• Short guides to the script, respectful speech, and how Marathi questions work

Works offline. No sign-in, no ads, no tracking.
```

**Category:** Education
**Tags:** Language learning, Education
**Contact email:** your email
**Privacy policy URL:** `https://Neeraj1610.github.io/privacy.html`

**Graphics** (in the `store/` folder):
- App icon 512×512: `icons/icon-512.png`
- Feature graphic 1024×500: `store/feature-graphic.png`
- Phone screenshots: `store/screenshot-1-lessons.png` to `store/screenshot-4-basics.png`

**App content answers:**
- Ads: **No**
- Data safety: **No data collected, no data shared**
- Target audience: **13+** (choose 13–15, 16–17 and 18+)
- Content rating questionnaire: category **Reference, News, or Educational**, answer **No** to everything

## Step 6 — Before you publish

- **Get a native Marathi speaker to review all 80 phrases** (script, pronunciation spelling and meaning). Claude wrote them carefully, but a language app lives or dies on accuracy and reviews will punish mistakes.
- Audio uses the phone's built-in voice. On phones without the Marathi voice installed, it falls back to a Hindi voice and the app tells the user how to install Marathi. Recording real native audio is the best upgrade for version 2.
- Check your employment contract's outside-work clause.

## Ideas for version 2

More lessons (family, office, doctor, festivals), real recorded audio, a Devanagari reading course, and a paid "Pro" unlock for advanced lessons.
