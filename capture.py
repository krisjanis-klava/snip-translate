"""mss screenshot of a selected screen region."""

from typing import Tuple

import mss
from PIL import Image


def grab_region(box: Tuple[int, int, int, int]) -> Image.Image:
    """Capture the given (x1, y1, x2, y2) region (absolute virtual-desktop
    coordinates) and return it as a PIL Image."""
    x1, y1, x2, y2 = box
    left, top = min(x1, x2), min(y1, y2)
    width, height = abs(x2 - x1), abs(y2 - y1)

    monitor = {"left": left, "top": top, "width": width, "height": height}
    with mss.mss() as sct:
        shot = sct.grab(monitor)
    return Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
