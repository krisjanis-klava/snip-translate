"""EasyOCR wrapper: recognizes text from a captured image and detects its language."""

import os
import shutil
from typing import Tuple

import numpy as np
from PIL import Image

import config

_reader = None  # lazily initialised — first load is slow, later calls are fast


def _get_reader():
    global _reader
    if _reader is None:
        import easyocr

        _reader = easyocr.Reader(config.OCR_LANGS)
    return _reader


def clear_model_cache() -> None:
    """Delete downloaded EasyOCR detection/recognition weights, so they get
    re-downloaded fresh the next time OCR runs."""
    global _reader
    import easyocr.config

    _reader = None
    model_dir = os.path.join(easyocr.config.MODULE_PATH, "model")
    shutil.rmtree(model_dir, ignore_errors=True)


def _detect_language(text: str) -> str:
    if not text.strip():
        return "unknown"
    try:
        from langdetect import detect

        return detect(text)
    except Exception:
        return "unknown"


def _reading_order(results) -> str:
    """Group detected text blocks into lines by y-overlap, then order each line
    left-to-right and lines top-to-bottom. A plain sort by (min_y, min_x) breaks
    on same-line words whose boxes jitter slightly in y (e.g. capital letters vs.
    descenders), which can reorder words within a single line."""
    boxes = []
    for bbox, text, _conf in results:
        ys = [p[1] for p in bbox]
        xs = [p[0] for p in bbox]
        boxes.append({"text": text, "top": min(ys), "bottom": max(ys), "left": min(xs)})

    boxes.sort(key=lambda b: b["top"])

    lines = []
    for box in boxes:
        placed = False
        for line in lines:
            # Same line if this box's vertical center falls within the line's span.
            center = (box["top"] + box["bottom"]) / 2
            if line["top"] <= center <= line["bottom"]:
                line["boxes"].append(box)
                line["top"] = min(line["top"], box["top"])
                line["bottom"] = max(line["bottom"], box["bottom"])
                placed = True
                break
        if not placed:
            lines.append({"top": box["top"], "bottom": box["bottom"], "boxes": [box]})

    lines.sort(key=lambda line: line["top"])
    line_texts = [
        " ".join(b["text"] for b in sorted(line["boxes"], key=lambda b: b["left"]))
        for line in lines
    ]
    return "\n".join(line_texts).strip()


def recognize(image: Image.Image) -> Tuple[str, str]:
    """Run OCR on a PIL image and return (text, detected_lang)."""
    reader = _get_reader()
    results = reader.readtext(np.array(image))

    full_text = _reading_order(results)

    return full_text, _detect_language(full_text)
