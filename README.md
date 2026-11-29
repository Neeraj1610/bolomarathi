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

The learner's neighbourhood is the course. Each person (Anna at the chai tapri, Joshi aunty next door, Raju at the gate, Shinde kaka's kirana shop, Sunanda mavshi's sabzi stall, Ganesh kaka the auto driver, Snehal in the office canteen, Dr. Kulkarni's clinic, Deshpande kaka the landlord, Kedar at the medical store, Sachin the delivery partner, Mangal mavshi the cook) unlocks in order:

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

## Native review checklist

Everything still needs a native Pune speaker's ear, but these lines are the ones Claude is least sure of. Tick each one off (or fix it) after review.

**New people (added Nov 2026)**

| Person | Line | Why it needs checking |
|---|---|---|
| Deshpande kaka | नळ गळतोय (nal galtoy) | Correct Marathi, but many Pune speakers may just say "नळ लीक होतोय". Which is more common? |
| Deshpande kaka | मी भाडं UPI ने पाठवतो / पाठवते | "UPI ने" vs "UPI वर" vs "GPay करतो": which do people actually say? |
| Deshpande kaka | डिपॉझिट परत मिळेल ना? | Tone check: is the tag "ना" polite enough with a landlord? |
| Deshpande kaka | हं, बघतो. पुढच्या आठवड्यात करू. | Natural for a landlord brushing it off? Spelling/pronunciation of आठवड्यात (aathavdyaat). |
| Deshpande kaka | आज नाही जमणार. उद्या सकाळी प्लंबर पाठवतो. | "जमणार" register: fine for an older man speaking to a tenant? |
| Kedar | मला ताप आलाय | Chose "ताप आलाय" over "ताप आहे" as more spoken. Confirm. |
| Kedar | जेवणाआधी की जेवणानंतर? | Spelling of जेवणाआधी (one word vs जेवणाच्या आधी) and whether "की" for "or" sounds natural here. |
| Kedar | याने झोप येते का? | "याने" vs "यामुळे": which is more natural? |
| Kedar | डॉक्टरची चिठ्ठी लागेल का? | Do Pune speakers say "चिठ्ठी" or just "प्रिस्क्रिप्शन"? |
| Kedar | हो, थोडी झोप येते. तीन दिवसांत बरं नाही वाटलं, तर डॉक्टरला दाखवा. | Long line; check flow and that "डॉक्टरला दाखवा" is the usual phrasing. Content is deliberately non-prescriptive (no drug named). |
| Sachin | तिसरा मजला | People often say "थर्ड फ्लोअर" to delivery partners. Keep Marathi or switch? |
| Sachin | गेटवर ठेवा (gatevar thevaa) | Spoken form and pronunciation of गेटवर. |
| Sachin | ऑनलाइन पेमेंट झालंय | Natural; check spelling ऑनलाइन/ऑनलाईन. |
| Sachin | OTP सांगतो / सांगते | Is the present tense natural for "I'll tell you", or would "सांगतो हं" / "देतो" be more usual? |
| Sachin | ठीक आहे. पण पैसे द्यायचे आहेत, एकशे वीस रुपये. | "एकशे वीस" vs "एकशेवीस" spelling; natural for a delivery partner? |
| Mangal mavshi | पगार एक तारखेला देईन (deyeen) | Pronunciation of देईन in simple Roman; "एक तारखेला" vs "एक तारखेला देतो". |
| Mangal mavshi | आज उशीर का झाला? | Could sound accusatory. Is there a softer everyday way to ask? |
| Mangal mavshi | बरं. मी तेल थोडं जास्त घालते, चव छान येते. | Natural speech for a cook? |
| Mangal mavshi | उद्या येणार का? / तुम्ही किती वाजता येता? | Register with house help: तुम्ही is used throughout, as per app rules. Confirm it doesn't sound stiff. |

**Existing people (re-review, Nov 2026)**

| Person | Line | Why it needs checking |
|---|---|---|
| Anna | शुभ सकाळ | Correct, but more written/WhatsApp than spoken. Many people just say नमस्कार in the morning. |
| Sunanda mavshi | याची किंमत किती? | Correct but a bit formal; at a sabzi stall "हे कसं दिलं?" may be more natural. Consider adding it. |
| Ganesh kaka | मीटरने चला | Check this is how people actually ask an auto to go by meter (vs "मीटरप्रमाणे"). |
| All | Pronunciation of final long ई | Older lines write मी as "mi" and नाही as "naahi" rather than doubling every long vowel. Kept consistent with that; confirm it reads well. |

**Fixes already made in the re-review:** Ganesh kaka, "स्टेशनला येणार का?": the Hindi meaning was the informal "स्टेशन चलोगे क्या?"; changed to the respectful "स्टेशन चलेंगे क्या?".
