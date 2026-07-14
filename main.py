"""Entry point: system tray icon + global hotkey registration."""

import os
import sys
import threading
import tkinter as tk
import traceback
from tkinter import messagebox

# EasyOCR's model-download progress bar prints Unicode block characters, which
# crashes under Windows' default cp1252 console encoding. Force UTF-8 output.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import pystray
from PIL import Image, ImageDraw
from pynput import keyboard

import config
import capture
import ocr
import overlay
import popup
import translate


def _tray_icon_image() -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((4, 4, 60, 60), radius=12, fill=(66, 133, 244, 255))
    draw.text((20, 16), "T", fill="white")
    return img


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.busy = False
        self.force_online = False
        self.tray_icon = pystray.Icon(
            "snip_translate",
            _tray_icon_image(),
            "Snip & Translate",
            menu=pystray.Menu(
                pystray.MenuItem("Snip now", self._on_snip_requested, default=True),
                pystray.MenuItem("Open config", self._open_config),
                pystray.MenuItem(
                    "Force online translation",
                    self._toggle_force_online,
                    checked=lambda _item: self.force_online,
                ),
                pystray.MenuItem("Check for model updates", self._on_check_updates),
                pystray.MenuItem("Clear model cache", self._on_clear_cache),
                pystray.MenuItem("Quit", self._quit),
            ),
        )

    def _open_config(self, _icon=None, _item=None):
        os.startfile(os.path.join(os.path.dirname(__file__), "config.py"))

    def _toggle_force_online(self, icon, _item):
        self.force_online = not self.force_online
        icon.notify(
            "Online translation forced." if self.force_online else "Online translation no longer forced.",
            "Snip & Translate",
        )

    def _on_snip_requested(self, _icon=None, _item=None):
        # Hotkey/tray callbacks run on a background thread; hop onto the Tk
        # main thread before touching any Tkinter objects.
        self.root.after(0, self.start_snip)

    def start_snip(self):
        if self.busy:
            return
        self.busy = True
        try:
            region = overlay.select_region(self.root)
        except Exception:
            traceback.print_exc()
            self.busy = False
            return
        if region is None:
            self.busy = False
            return
        bubble = popup.show_processing(self.root, region)
        threading.Thread(target=self._process_snip, args=(region, bubble), daemon=True).start()

    def _process_snip(self, region, bubble):
        try:
            image = capture.grab_region(region)
            text, detected_lang = ocr.recognize(image)
            if not text:
                self.root.after(0, lambda: popup.show_error(self.root, region, "No text detected."))
                return
            translated = translate.translate_text(
                text, detected_lang, config.TARGET_LANG, force_online=self.force_online
            )
        except Exception:
            traceback.print_exc()
            self.root.after(
                0,
                lambda: popup.show_error(
                    self.root, region, "Translation failed — see console for details."
                ),
            )
            return
        finally:
            self.busy = False
            self.root.after(0, bubble.close)

        self.root.after(
            0,
            lambda: popup.show_popup(
                self.root, region, detected_lang, config.TARGET_LANG, text, translated
            ),
        )

    def _on_check_updates(self, _icon=None, _item=None):
        if self.busy:
            return
        self.busy = True
        threading.Thread(target=self._check_updates, daemon=True).start()

    def _check_updates(self):
        try:
            upgraded = translate.check_for_updates()
        except Exception:
            traceback.print_exc()
            self.tray_icon.notify("Failed to check for model updates — see console.", "Snip & Translate")
            return
        finally:
            self.busy = False

        if upgraded:
            self.tray_icon.notify("Updated: " + ", ".join(upgraded), "Snip & Translate")
        else:
            self.tray_icon.notify("All translation packages are already up to date.", "Snip & Translate")

    def _on_clear_cache(self, _icon=None, _item=None):
        # Tray callbacks run on a background thread; the confirmation dialog
        # needs the Tk main thread.
        self.root.after(0, self._confirm_clear_cache)

    def _confirm_clear_cache(self):
        if self.busy:
            return
        confirmed = messagebox.askyesno(
            "Snip & Translate",
            "This deletes the downloaded OCR and translation models. They'll be "
            "re-downloaded the next time they're needed. Continue?",
        )
        if not confirmed:
            return
        self.busy = True
        threading.Thread(target=self._clear_cache, daemon=True).start()

    def _clear_cache(self):
        try:
            ocr.clear_model_cache()
            translate.clear_model_cache()
        except Exception:
            traceback.print_exc()
            self.tray_icon.notify("Failed to clear model cache — see console.", "Snip & Translate")
            return
        finally:
            self.busy = False

        self.tray_icon.notify("Model cache cleared.", "Snip & Translate")

    def _quit(self, _icon=None, _item=None):
        self.tray_icon.stop()
        self.root.after(0, self.root.quit)

    def run(self):
        listener = keyboard.GlobalHotKeys({config.HOTKEY: self._on_snip_requested})
        listener.start()

        tray_thread = threading.Thread(target=self.tray_icon.run, daemon=True)
        tray_thread.start()

        self.root.mainloop()
        listener.stop()


if __name__ == "__main__":
    App().run()
