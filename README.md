# Anki-Generator

Erzeugt Anki-Karten aus Sätzen in einer Fremdsprache: Übersetzung ins Deutsche (Google Translate) und Audio (gTTS).

Pro Satz entstehen zwei Karten:
- **Audio → Text**: Audio hören, Hinweis-Button zeigt den Originalsatz, Rückseite zeigt die Übersetzung
- **Deutsch → Fremdsprache**: deutscher Satz, Rückseite mit Original und Audio

## Benutzung

Voraussetzung: [uv](https://docs.astral.sh/uv/). Die Pakete lädt uv automatisch.

```bash
uv run anki_karten.py ro                 # Sätze einfügen, mit Strg+D abschließen
uv run anki_karten.py ro beispiele_ro.txt
uv run anki_karten.py fr --no-open       # nur .apkg erzeugen, nicht in Anki öffnen
```

Eine Zeile entspricht einem Satz. Die `.apkg`-Datei öffnet sich danach in Anki, dort den Import bestätigen.
Die Karten landen im Deck `Vokabeln::<Sprache>`. Wenn du dieselben Sätze erneut importierst, entstehen keine Duplikate.
