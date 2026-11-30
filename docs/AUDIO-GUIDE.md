# Recorded audio guide (ElevenLabs)

The app can play recorded mp3 files instead of the phone's voice. This fixes two iPhone problems: there is no Marathi voice (a Hindi voice mispronounces sounds like ळ), and the phone's voice is muted by the silent switch, while recorded audio still plays.

You don't have to record everything at once. Any file that is missing is read by the phone's voice, as before. Record one character, upload, check, then do the next.

## How the app finds a file

| What | File name | Example |
|---|---|---|
| Phrase (default / male form) | `audio/<personId>-p-<code>.mp3` | `audio/anna-p-6omnql.mp3` |
| Phrase, female form | `audio/<personId>-p-<code>-f.mp3` | `audio/joshi-p-…-f.mp3` |
| A line the character says in the conversation | `audio/<personId>-t-<code>.mp3` (`-fast` for quick lines) | `audio/anna-t-….mp3` |

`<code>` is a short code made from the Marathi sentence itself. If phrases are reordered, nothing needs re-recording; if a sentence is corrected, it gets a new code, so the old recording is never played for the new words.

You don't need to work these out. `docs/audio-script.csv` lists every file the app can play (165 at the moment), with the Marathi text, the pronunciation, the English meaning and a voice suggestion. Open it in Google Sheets and tick off rows as you go.

- **Slow** button: the app plays the same file at 70% speed and keeps the pitch the same, so you don't need slow versions.
- **Your line in a conversation**: the app reuses the phrase file. No separate recording needed.
- **Dr. Kulkarni**: the lines whose file names end in `-fast` are marked FAST in the CSV. Generate them at a quick, real-doctor pace. The repeat line without `-fast` is the slow, broken-up version.
- **`___` in a phrase** (e.g. "माझं नाव ___ आहे") is a blank for the learner's name. Leave a short pause there.
- **Male and female forms**: some phrases change with the speaker (मी राहतो / मी राहते). The CSV tells you when a file needs the other gender's voice.

## After adding new people or phrases

Re-run the script so the CSV matches the app:

```
python3 tools/make_audio_script.py
```

It reads `PEOPLE` from `index.html` (it needs `node` installed) and rewrites `docs/audio-script.csv`. If you add a new character, add a voice note for them in `VOICES` at the top of the script.

Important: file numbers follow the order of phrases and conversation steps. If you insert, delete or reorder phrases or steps for a person, their numbers shift. Re-run the script and rename or re-record that person's files to match.

## 1. Pick the model

In ElevenLabs Text to Speech, choose a model that lists **Marathi** as a supported language. In late 2026, ElevenLabs' [supported languages page](https://elevenlabs.io/docs/help-center/other/what-languages-do-you-support) listed Marathi for Eleven v3 and Eleven v4, but not for Multilingual v2 or the Flash models. Models change often, so check that page before you start. Don't trust what you remember. Check prices and character limits on your own plan page too.

Paste the **Devanagari text** (`text_marathi` column), not the Roman pronunciation. The model reads Devanagari far better.

## 2. Pick one voice per character

- Use the `voice_suggestion` column (gender, age, style). Browse the Voice Library and filter by Indian accent or Hindi/Marathi where possible.
- Before you commit to a voice, test it on 3 hard lines: one with ळ (e.g. "शुभ सकाळ"), one with ण or ञ, and one question. Keep the voice only if all 3 sound right to a Marathi ear.
- Use the **same voice and settings** for all of a character's files. Write the voice name next to the character in the sheet.
- Use different voices for different characters, so they sound like different people.

## 3. Settings for clear speech

Setting names vary by model. Go for:
- **Stability**: towards the stable or robust end. You want the same clear delivery every time, not expressive acting.
- **Speed** (if offered): slightly below normal, about 0.9. Learners need clear words, but it should still sound natural. (The app's Slow button handles very slow.)
- **Style exaggeration**: low or off.
- One phrase per generation. Generate 2 or 3 takes of anything tricky and keep the best one.
- If a word comes out wrong, try adding a comma or a full stop (e.g. "हो." instead of "हो"). Very short one-word lines often sound better with punctuation.

**Get a native speaker to check.** The model can still get Marathi wrong. Have a Marathi speaker listen to each character's first few files.

## 4. Export small mp3 files

- Format: **mp3**. Pick the lowest mp3 quality your plan offers (for example 64 kbps or lower, if it's there). A 2-second phrase is then only a few tens of KB. Speech doesn't need high bitrate, and small files load fast on mobile data.
- Rename each download to the exact `file_name` from the CSV: all lower case, `.mp3` at the end, no spaces, no "(1)". Example: `anna-p0.mp3`.
- Names must match exactly. `Anna-p0.mp3` or `anna-p0.MP3` will not be found on GitHub Pages.

## 5. Upload to GitHub from your phone

The code that plays recordings is on the `overnight-audio` branch. It has to be merged into `main` first, or GitHub Pages won't use your files.

1. Open github.com/Neeraj1610/bolomarathi in your phone browser. If GitHub keeps pushing you to the app, switch to "Desktop site".
2. **The first time only**, create the folder: **Add file → Create new file**, type `audio/.keep` as the name, then **Commit changes**.
3. Open the `audio` folder, then **Add file → Upload files**. Choose your mp3s (you can pick several at once) and **Commit changes** straight to `main`.
4. Wait 1–2 minutes for GitHub Pages to publish (the Actions tab goes green).

## 6. Check it in the app

1. Open the app. If it's installed, close it fully and open it again, so it gets the new version.
2. Open the character you recorded and tap play on a phrase. You should hear your ElevenLabs voice, not the phone's voice.
3. On iPhone, turn the **silent switch on**: recorded audio should still play.
4. Tap **Slow** and check that it's slower and still at the same pitch.
5. Play a few phrases once with the internet on, then turn on airplane mode. They should still play, because the app saves each recording the first time it plays.

**If a file doesn't play**, the app uses the phone's voice for it and shows no error. Check the file name and folder, then open `https://<your-pages-url>/audio/anna-p0.mp3` in the browser to see if it's there. The app remembers missing files until you close it, so after uploading a fix, close and reopen the app.

**If you replace a recording that already exists** (same file name), phones that already played it keep the old copy. To push the new one out, open `sw.js` and change `AUDIO_CACHE = 'pt-audio'` to `'pt-audio-2'` (then `-3`, and so on). Also bump `CACHE` as usual.
