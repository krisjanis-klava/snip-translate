"""Tkinter fullscreen selection overlay — rubber-band rectangle across the virtual desktop."""

import ctypes
import tkinter as tk
from typing import Optional, Tuple

# Virtual-desktop metrics (covers all monitors, including ones left/above the primary,
# which winfo_screenwidth/height on their own don't reliably report on Windows).
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79


def virtual_screen_bounds() -> Tuple[int, int, int, int]:
    """Bounds of the full virtual desktop (all monitors) as (x, y, width, height)."""
    user32 = ctypes.windll.user32
    x = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
    y = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
    w = user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
    h = user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
    return x, y, w, h


def select_region(root: tk.Tk) -> Optional[Tuple[int, int, int, int]]:
    """Dim the screen, let the user drag a rectangle, and return its bounds in
    absolute virtual-desktop coordinates as (x1, y1, x2, y2), or None if cancelled.

    Blocks (via a nested mainloop) until the selection is made or Escape is pressed.
    """
    vx, vy, vw, vh = virtual_screen_bounds()

    overlay = tk.Toplevel(root)
    overlay.geometry(f"{vw}x{vh}+{vx}+{vy}")
    overlay.overrideredirect(True)
    overlay.attributes("-alpha", 0.3)
    overlay.attributes("-topmost", True)
    overlay.configure(bg="black")
    overlay.focus_force()

    canvas = tk.Canvas(overlay, bg="black", highlightthickness=0, cursor="cross")
    canvas.pack(fill="both", expand=True)

    result = {"box": None}
    start = {"x": 0, "y": 0}
    rect_id = {"id": None}

    def on_press(event):
        start["x"], start["y"] = event.x, event.y
        if rect_id["id"] is not None:
            canvas.delete(rect_id["id"])
        rect_id["id"] = canvas.create_rectangle(
            event.x, event.y, event.x, event.y, outline="red", width=2
        )

    def on_drag(event):
        if rect_id["id"] is not None:
            canvas.coords(rect_id["id"], start["x"], start["y"], event.x, event.y)

    def on_release(event):
        x1, y1 = start["x"], start["y"]
        x2, y2 = event.x, event.y
        left, right = sorted((x1, x2))
        top, bottom = sorted((y1, y2))
        # Translate from overlay-local coords to absolute virtual-desktop coords.
        result["box"] = (left + vx, top + vy, right + vx, bottom + vy)
        overlay.destroy()

    def on_escape(_event):
        result["box"] = None
        overlay.destroy()

    canvas.bind("<ButtonPress-1>", on_press)
    canvas.bind("<B1-Motion>", on_drag)
    canvas.bind("<ButtonRelease-1>", on_release)
    overlay.bind("<Escape>", on_escape)

    overlay.grab_set()
    overlay.wait_window()

    box = result["box"]
    if box is None:
        return None
    x1, y1, x2, y2 = box
    if abs(x2 - x1) < 3 or abs(y2 - y1) < 3:
        return None  # treat a near-zero drag as a cancelled selection
    return box
