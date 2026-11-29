#!/usr/bin/env python3
"""Build docs/audio-script.csv: one row per recording the app can play.

Reads the PEOPLE array from index.html (evaluated with node), and lists
  audio/<personId>-p<index>.mp3     each phrase (male / default form)
  audio/<personId>-p<index>-f.mp3   the female form, where a phrase has one
  audio/<personId>-t<stepIndex>.mp3 each line a character says in the conversation

Run from anywhere:  python3 tools/make_audio_script.py
Re-run it whenever people, phrases or conversation lines change.
"""
import csv, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'index.html')
OUT = os.path.join(ROOT, 'docs', 'audio-script.csv')

# Voice notes per character id: (gender, age feel / style). New people fall back to a generic note.
VOICES = {
    'anna':     ('male', '50s, warm chai-stall owner, relaxed and friendly'),
    'joshi':    ('female', '60s, kind but proper Pune aunty, clear'),
    'raju':     ('male', '40s, building watchman, helpful, plain-spoken'),
    'shinde':   ('male', '60s, kirana shop owner, calm and unhurried'),
    'sunanda':  ('female', '50s, sabzi seller, lively market voice'),
    'ganesh':   ('male', '50s, auto driver, brisk and street-smart'),
    'snehal':   ('female', 'late 20s, office colleague, friendly and casual'),
    'kulkarni': ('male', '40s, busy doctor, quick and matter-of-fact'),
}
GAP = ' | ___ is a blank for a name: leave a short pause there'


def load_people():
    html = open(SRC, encoding='utf-8').read()
    m = re.search(r'const PEOPLE=(\[.*?\n\]);', html, re.S)
    if not m:
        sys.exit('Could not find "const PEOPLE=[ ... ];" in index.html')
    js = 'const PEOPLE=' + m.group(1) + ';process.stdout.write(JSON.stringify(PEOPLE));'
    res = subprocess.run(['node', '-e', js], capture_output=True, text=True)
    if res.returncode:
        sys.exit('node could not read PEOPLE:\n' + res.stderr)
    return json.loads(res.stdout)


def main():
    people = load_people()
    rows = []
    for p in people:
        gender, feel = VOICES.get(p['id'], ('?', 'pick a voice that fits the role'))
        voice = f"{p['name']} ({p['role']}): {gender}, {feel}"
        for i, ph in enumerate(p['phrases']):
            gap = GAP if '___' in ph[0] else ''
            has_f = len(ph) > 5 and ph[5] and ph[5][0] != ph[0]
            main = voice
            if has_f and gender == 'female':
                main = f"{p['name']} ({p['role']}): use a MALE voice for this file (the form a man says)"
            rows.append([f"{p['id']}-p{i}.mp3", p['name'], main + gap, ph[0], ph[1], ph[2]])
            if len(ph) > 5 and ph[5]:
                fem = ph[5]
                note = (voice if gender == 'female' or fem[0] == ph[0] else
                        f"{p['name']} ({p['role']}): use a FEMALE voice for this file (the form a woman says)")
                rows.append([f"{p['id']}-p{i}-f.mp3", p['name'], note + gap,
                             fem[0], fem[1], ph[2] + ' (said by a woman)'])
        for j, s in enumerate(p['talk']):
            if s.get('them'):
                t = s['them']
                v = voice + (GAP if '___' in t[0] else '')
                if s.get('rate', 1) > 1:
                    v += ' | say this FAST, as the character would in real life'
                rows.append([f"{p['id']}-t{j}.mp3", p['name'], v, t[0], t[1], t[2]])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    # utf-8-sig so Excel / Google Sheets open the Devanagari correctly
    with open(OUT, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['file_name', 'person', 'voice_suggestion', 'text_marathi', 'pronunciation_hint', 'english'])
        w.writerows(rows)
    print(f'Wrote {len(rows)} lines to {os.path.relpath(OUT, ROOT)}')


if __name__ == '__main__':
    main()
