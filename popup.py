"""Frameless result popup shown near the selection after OCR + translation."""

import tkinter as tk
from tkinter import font as tkfont

import config
from overlay import virtual_screen_bounds

COLLAPSE_CHAR_LIMIT = 220
POPUP_WIDTH = 360


def _copy_to_clipboard(root: tk.Tk, text: str) -> None:
    root.clipboard_clear()
    root.clipboard_append(text)
    root.update()  # keep the clipboard contents after the app loses focus


def show_popup(
    root: tk.Tk,
    region: tuple,
    detected_lang: str,
    target_lang: str,
    original_text: str,
    translated_text: str,
) -> None:
    """Display the OCR/translation result near the bottom-right of `region`.
    Copies translated_text to the clipboard immediately."""
    _copy_to_clipboard(root, translated_text)

    _x1, _y1, x2, y2 = region

    win = tk.Toplevel(root)
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    win.configure(bg="#1e1e1e", padx=1, pady=1)

    frame = tk.Frame(win, bg="#2b2b2b")
    frame.pack(fill="both", expand=True)

    header_font = tkfont.Font(family="Segoe UI", size=9, weight="bold")
    body_font = tkfont.Font(family="Segoe UI", size=10)
    translated_font = tkfont.Font(family="Segoe UI", size=12, weight="bold")

    header = tk.Label(
        frame,
        text=f"[{detected_lang.upper()} → {target_lang.upper()}]",
        font=header_font,
        fg="#8ab4f8",
        bg="#2b2b2b",
        anchor="w",
    )
    header.pack(fill="x", padx=10, pady=(8, 4))

    def add_text_block(text: str, font, fg, collapse: bool):
        display_text = text
        collapsed = collapse and len(text) > COLLAPSE_CHAR_LIMIT

        label = tk.Label(
            frame,
            text=display_text[:COLLAPSE_CHAR_LIMIT] + "…" if collapsed else display_text,
            font=font,
            fg=fg,
            bg="#2b2b2b",
            anchor="w",
            justify="left",
            wraplength=POPUP_WIDTH - 20,
        )
        label.pack(fill="x", padx=10, pady=(0, 4))

        if collapsed:
            state = {"expanded": False}

            def toggle(_event=None):
                state["expanded"] = not state["expanded"]
                label.config(text=display_text if state["expanded"] else display_text[:COLLAPSE_CHAR_LIMIT] + "…")

            more = tk.Label(
                frame, text="show more / less", font=("Segoe UI", 8, "italic"),
                fg="#8ab4f8", bg="#2b2b2b", anchor="w", cursor="hand2",
            )
            more.pack(fill="x", padx=10, pady=(0, 4))
            more.bind("<Button-1>", toggle)

    add_text_block(original_text, body_font, "#bbbbbb", collapse=True)

    separator = tk.Frame(frame, bg="#444444", height=1)
    separator.pack(fill="x", padx=10, pady=4)

    add_text_block(translated_text, translated_font, "#ffffff", collapse=False)

    button_row = tk.Frame(frame, bg="#2b2b2b")
    button_row.pack(fill="x", padx=10, pady=(4, 8))

    def do_copy(_event=None):
        _copy_to_clipboard(root, translated_text)
        copy_btn.config(text="Copied!")
        win.after(1200, lambda: copy_btn.config(text="Copy"))

    copy_btn = tk.Button(
        button_row, text="Copy", command=do_copy, bg="#3c3c3c", fg="white",
        activebackground="#4c4c4c", activeforeground="white", relief="flat", padx=10,
    )
    copy_btn.pack(side="right")

    def dismiss(_event=None):
        win.destroy()

    win.bind("<Button-1>", dismiss)
    frame.bind("<Button-1>", dismiss)
    header.bind("<Button-1>", dismiss)
    # Widgets that have their own click behaviour opt out of the blanket dismiss handler.
    copy_btn.unbind("<Button-1>")
    copy_btn.bind("<Button-1>", do_copy)

    win.after(config.POPUP_TIMEOUT_MS, lambda: win.winfo_exists() and win.destroy())

    win.update_idletasks()
    popup_w = win.winfo_reqwidth()
    popup_h = win.winfo_reqheight()

    vx, vy, vw, vh = virtual_screen_bounds()
    pos_x = min(max(x2, vx), vx + vw - popup_w)
    pos_y = min(max(y2, vy), vy + vh - popup_h)
    win.geometry(f"{popup_w}x{popup_h}+{pos_x}+{pos_y}")
