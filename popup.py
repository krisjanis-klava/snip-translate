"""Frameless result popup shown near the selection after OCR + translation."""

import tkinter as tk
from tkinter import font as tkfont

import config
from overlay import virtual_screen_bounds

COLLAPSE_CHAR_LIMIT = 220
POPUP_WIDTH = 360
FADE_STEPS = 20


def _copy_to_clipboard(root: tk.Tk, text: str) -> None:
    root.clipboard_clear()
    root.clipboard_append(text)
    root.update()  # keep the clipboard contents after the app loses focus


def _position_window(win: tk.Toplevel, region: tuple) -> None:
    """Place `win` near the bottom-right of `region`, clamped to the virtual desktop."""
    _x1, _y1, x2, y2 = region

    win.update_idletasks()
    w = win.winfo_reqwidth()
    h = win.winfo_reqheight()

    vx, vy, vw, vh = virtual_screen_bounds()
    pos_x = min(max(x2, vx), vx + vw - w)
    pos_y = min(max(y2, vy), vy + vh - h)
    win.geometry(f"{w}x{h}+{pos_x}+{pos_y}")


def show_processing(root: tk.Tk, region: tuple) -> tk.Toplevel:
    """Show a small "Translating…" bubble near `region` immediately, so the user
    gets feedback while OCR/translation run in the background. Returns the
    Toplevel; call its `.close()` method (not `.destroy()`) once done, so the
    animation's `after()` job gets cancelled cleanly."""
    win = tk.Toplevel(root)
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    win.configure(bg="#1e1e1e", padx=1, pady=1)

    frame = tk.Frame(win, bg="#2b2b2b")
    frame.pack(fill="both", expand=True)

    body_font = tkfont.Font(family="Segoe UI", size=10)
    label = tk.Label(
        frame, text="Translating", font=body_font, fg="#bbbbbb", bg="#2b2b2b",
        padx=14, pady=10,
    )
    label.pack()

    dots = {"n": 0}
    job = {"id": None}

    def animate():
        dots["n"] = (dots["n"] + 1) % 4
        label.config(text="Translating" + "." * dots["n"])
        job["id"] = win.after(400, animate)

    animate()

    def close():
        if job["id"] is not None:
            try:
                win.after_cancel(job["id"])
            except tk.TclError:
                pass
        if win.winfo_exists():
            win.destroy()

    win.close = close

    _position_window(win, region)
    return win


def show_error(root: tk.Tk, region: tuple, message: str) -> None:
    """Show a brief error bubble near `region` so a failed OCR/translation
    attempt doesn't just vanish with no feedback."""
    win = tk.Toplevel(root)
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    win.configure(bg="#1e1e1e", padx=1, pady=1)

    frame = tk.Frame(win, bg="#3a2020")
    frame.pack(fill="both", expand=True)

    body_font = tkfont.Font(family="Segoe UI", size=10)
    label = tk.Label(
        frame, text=message, font=body_font, fg="#ff8a80", bg="#3a2020",
        anchor="w", justify="left", wraplength=POPUP_WIDTH - 20, padx=14, pady=10,
    )
    label.pack()

    def dismiss(_event=None):
        if win.winfo_exists():
            win.destroy()

    win.bind("<Button-1>", dismiss)
    win.after(5000, dismiss)

    _position_window(win, region)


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

    # --- auto-dismiss: a dwell timer, then a fade-out, unless pinned ---
    lifecycle = {"pinned": False, "dismiss_job": None, "fade_job": None}

    def cancel_timers():
        if lifecycle["dismiss_job"] is not None:
            win.after_cancel(lifecycle["dismiss_job"])
            lifecycle["dismiss_job"] = None
        if lifecycle["fade_job"] is not None:
            win.after_cancel(lifecycle["fade_job"])
            lifecycle["fade_job"] = None

    def fade_step(i):
        if not win.winfo_exists() or lifecycle["pinned"]:
            return
        if i >= FADE_STEPS:
            win.destroy()
            return
        win.attributes("-alpha", max(0.0, 1.0 - i / FADE_STEPS))
        lifecycle["fade_job"] = win.after(max(1, config.POPUP_FADE_MS // FADE_STEPS), fade_step, i + 1)

    def start_fade(_=None):
        if lifecycle["pinned"] or not win.winfo_exists():
            return
        fade_step(0)

    def schedule_dismiss():
        cancel_timers()
        lifecycle["dismiss_job"] = win.after(config.POPUP_TIMEOUT_MS, start_fade)

    def toggle_pin(_event=None):
        lifecycle["pinned"] = not lifecycle["pinned"]
        if lifecycle["pinned"]:
            cancel_timers()
            win.attributes("-alpha", 1.0)
            pin_btn.config(text="📌 Pinned", bg="#3a5a8a", activebackground="#4a6a9a")
        else:
            pin_btn.config(text="📌 Pin", bg="#3c3c3c", activebackground="#4c4c4c")
            schedule_dismiss()

    pin_btn = tk.Button(
        button_row, text="📌 Pin", command=toggle_pin, bg="#3c3c3c", fg="white",
        activebackground="#4c4c4c", activeforeground="white", relief="flat", padx=10,
    )
    pin_btn.pack(side="right", padx=(0, 6))

    def dismiss(_event=None):
        cancel_timers()
        win.destroy()

    # A binding on the Toplevel itself is inherited by every descendant widget
    # (Tk puts the toplevel's path in each child's bindtags), so this alone
    # makes clicking anywhere in the popup dismiss it — no need to also bind
    # frame/header individually.
    win.bind("<Button-1>", dismiss)

    # Buttons have their own click behaviour, so drop the inherited toplevel
    # bindtag on them; otherwise the same click would both run their command
    # and immediately dismiss the popup underneath it.
    def _opt_out_of_dismiss(widget):
        tags = [t for t in widget.bindtags() if t != str(win)]
        widget.bindtags(tuple(tags))

    _opt_out_of_dismiss(copy_btn)
    _opt_out_of_dismiss(pin_btn)

    schedule_dismiss()

    _position_window(win, region)
