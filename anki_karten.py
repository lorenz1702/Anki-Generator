# /// script
# requires-python = ">=3.10"
# dependencies = ["genanki", "gtts"]
# ///
"""Anki-Karten aus Fremdsprachen-Sätzen: Übersetzung ins Deutsche + Audio.

Benutzung:
    uv run anki_karten.py ro                 # Sätze einfügen, dann Strg+D
    uv run anki_karten.py ro vokabeln.txt    # aus Datei
    uv run anki_karten.py fr --no-open       # .apkg nur erzeugen, nicht öffnen

Eine Zeile = eine Karte (Leerzeilen werden ignoriert).
"""

import argparse
import hashlib
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import json
import urllib.parse
import urllib.request

import genanki
from gtts import gTTS

SPRACHEN = {
    "ro": "Rumänisch",
    "fr": "Französisch",
    "it": "Italienisch",
    "es": "Spanisch",
    "pl": "Polnisch",
    "tr": "Türkisch",
    "en": "Englisch",
    "pt": "Portugiesisch",
}
ZIELSPRACHE = "de"
HIER = Path(__file__).resolve().parent

# Feste IDs: dieselben Kartentypen bei jedem Import -> keine Duplikat-Modelle in Anki
MODELL_AUDIO = genanki.Model(
    1607392321,
    "Audio Hint Model (Audio → Text)",
    fields=[{"name": "Front"}, {"name": "Back"}, {"name": "Audio"}],
    templates=[{
        "name": "Card 1: Audio to Text",
        "qfmt": "{{Audio}}<br><br><button onclick=\"document.getElementById('hint').style.display='block';\">Show Hint</button><div id='hint' style='display:none;'>{{Front}}</div>",
        "afmt": "{{Audio}}<br><br><b>Hint:</b> {{Front}}<br><hr>{{Back}}",
    }],
)
MODELL_TEXT = genanki.Model(
    2607392321,
    "Audio Hint Model (Deutsch → Fremdsprache)",
    fields=[{"name": "Front"}, {"name": "Back"}, {"name": "Audio"}],
    templates=[{
        "name": "Card 2: Text to Audio",
        "qfmt": "{{Front}}",
        "afmt": "{{Front}}<br><hr>{{Back}}<br>{{Audio}}",
    }],
)


def uebersetze(text: str, quelle: str, ziel: str = ZIELSPRACHE) -> str:
    """Google Translate über den offenen API-Endpunkt (kein Key, kein Captcha)."""
    url = "https://translate.googleapis.com/translate_a/single?" + urllib.parse.urlencode(
        {"client": "gtx", "sl": quelle, "tl": ziel, "dt": "t", "q": text})
    with urllib.request.urlopen(url, timeout=15) as r:
        daten = json.load(r)
    return "".join(teil[0] for teil in daten[0] if teil[0])


def stabile_id(text: str) -> int:
    return int(hashlib.sha1(text.encode()).hexdigest()[:8], 16) + (1 << 30)


def main() -> None:
    p = argparse.ArgumentParser(description="Anki-Karten mit Übersetzung und Audio erzeugen.")
    p.add_argument("sprache", help="Sprachcode der Fremdsprache, z. B. ro, fr, it, es, pl, tr")
    p.add_argument("datei", nargs="?", help="Textdatei (sonst Eingabe einfügen, Ende mit Strg+D)")
    p.add_argument("--no-open", action="store_true", help=".apkg nicht automatisch in Anki öffnen")
    args = p.parse_args()
    lang = args.sprache.lower()
    sprachname = SPRACHEN.get(lang, lang)

    if args.datei:
        roh = Path(args.datei).read_text(encoding="utf-8")
    else:
        print(f"Sätze auf {sprachname} einfügen (eine pro Zeile), dann Strg+D:")
        roh = sys.stdin.read()
    zeilen = list(dict.fromkeys(z.strip() for z in roh.splitlines() if z.strip()))
    if not zeilen:
        sys.exit("Keine Sätze eingegeben.")

    deck = genanki.Deck(stabile_id(f"deck-{lang}"), f"Vokabeln::{sprachname}")
    tmp = Path(tempfile.mkdtemp(prefix="anki_audio_"))
    medien = []

    for i, original in enumerate(zeilen, 1):
        deutsch = uebersetze(original, lang)
        # Eindeutiger Dateiname, damit Anki keine Audios anderer Karten überschreibt
        audio_name = f"{lang}_{hashlib.sha1(original.encode()).hexdigest()[:12]}.mp3"
        audio_pfad = tmp / audio_name
        gTTS(text=original, lang=lang).save(str(audio_pfad))
        medien.append(str(audio_pfad))
        sound = f"[sound:{audio_name}]"

        deck.add_note(genanki.Note(model=MODELL_AUDIO, fields=[original, deutsch, sound],
                                   guid=genanki.guid_for(lang, original, "audio")))
        deck.add_note(genanki.Note(model=MODELL_TEXT, fields=[deutsch, original, sound],
                                   guid=genanki.guid_for(lang, original, "text")))
        print(f"{i:>3}. {original}  →  {deutsch}")

    ausgabe = HIER / f"{sprachname}_{datetime.now():%Y-%m-%d_%H%M}.apkg"
    paket = genanki.Package(deck)
    paket.media_files = medien
    paket.write_to_file(str(ausgabe))
    print(f"\n{len(zeilen)} Sätze → {2 * len(zeilen)} Karten: {ausgabe}")

    if not args.no_open:
        subprocess.Popen(["xdg-open", str(ausgabe)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("Wird in Anki geöffnet – dort den Import bestätigen.")


if __name__ == "__main__":
    main()
