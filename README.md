# Snip & Translate

Draw a selection rectangle over any part of your screen, OCR the text, translate it,
and see the result in a popup — like Google Lens, for the desktop. Windows 11, fully offline.

## Setup

```
pip install -r requirements.txt
python main.py
```

The app runs in the system tray (no console window needed once packaged). Right-click
the tray icon for "Snip now", "Open config", and "Quit".

### First run

The first run downloads Argos Translate language models on demand (as needed per
detected language, ~200 MB depending on the language pair) — this is expected and only
happens once per language pair. EasyOCR also downloads its detection/recognition models
on first use.

## Usage

1. Press `Ctrl+Shift+T` (or use "Snip now" in the tray menu).
2. The screen dims — drag a rectangle over the text you want translated. Press `Esc` to cancel.
3. On release, OCR + translation run automatically.
4. A popup appears near your selection showing the detected language, original text, and
   translation. The translated text is copied to your clipboard automatically.
5. Click the popup (or wait 8 seconds) to dismiss it.

## Configuration

All settings live in `config.py` — there's no settings UI by design. Edit the file directly:

- `TARGET_LANG` — language code to translate into (default `en`).
- `OCR_LANGS` — list of language codes EasyOCR should recognize (default
  `['en', 'lv', 'nl', 'fr', 'de', 'es']`). Add more codes to widen recognition, but note
  each additional language increases EasyOCR's model load time and memory use.
- `HOTKEY` — the global hotkey combo (pynput format, default `<ctrl>+<shift>+t`).
- `POPUP_TIMEOUT_MS` — how long the result popup stays open before auto-dismissing.

## Known issues

- The first OCR call after starting the app takes ~5 seconds while EasyOCR loads its
  model into memory. Subsequent snips are much faster.
- Language detection (used to decide whether translation is needed, and to pick the
  right Argos package) runs on the OCR'd text via `langdetect`; very short or noisy
  snippets can be misdetected.

## Out of scope (v1)

Settings UI, handwriting recognition, image translation (text embedded in complex
backgrounds), translation history, and Linux/macOS support.
