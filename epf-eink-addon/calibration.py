# -*- coding: utf-8 -*-
"""Panel colour calibration (FR-038 / FR-039, Phase 1).

Measures what a specific Waveshare Spectra-6 panel *actually* displays for the six
reference colours, and stores the result as a per-panel ``calibration.json`` so the
frame can be rendered toward the measured palette instead of the tuned reference.

Phase 1 delivers the measured palette only (dot gain is stored at its default and
refined in Phase 2). The module is deliberately free of any ``app.py`` import so it
stays unit-testable; it only needs the compiled ``cpy`` module and Pillow/numpy.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

# =============== CONSTANTS ===============
#: Frame buffer size (the Waveshare 7.3" panel resolution).
CARD_W: int = 800
CARD_H: int = 480
#: Default dot gain (upstream 1.4.2 constant); Phase 1 stores it, Phase 2 refines it.
DEFAULT_DOT_GAIN: float = 0.13
#: Photos required for a measurement (upstream 3..8; one photo is not a measurement).
MIN_PHOTOS: int = 3
MAX_PHOTOS: int = 8
#: The corner markers are these 20x20 white squares; a card is "present" when all four
#: regions read white within this tolerance (a guard against photographing the wrong thing).
CORNER_SIZE: int = 20
CORNER_WHITE_TOL: int = 24

#: The six colour cells, in palette index order [black, white, yellow, red, blue, green].
#: Each is (x0, y0, x1, y1) in the 800x480 card. The layout is a documented constant so
#: a synthetic card can be rebuilt byte-for-byte in tests.
COLOR_CELLS: List[Tuple[int, int, int, int]] = [
    (0,   30, 133, 170),   # 0 black
    (133, 30, 266, 170),   # 1 white
    (266, 30, 400, 170),   # 2 yellow
    (400, 30, 533, 170),   # 3 red
    (533, 30, 666, 170),   # 4 blue
    (666, 30, 800, 170),   # 5 green
]
#: Unambiguous black / white reference pair (middle row), used to sanity-check the read.
BLACK_REF: Tuple[int, int, int, int] = (0, 210, 400, 300)
WHITE_REF: Tuple[int, int, int, int] = (400, 210, 800, 300)
#: Two 2-bit checkerboards (bottom row) - the frame uses these to lock its 2-bit block.
CHECK1: Tuple[int, int, int, int] = (0, 340, 400, 460)
CHECK2: Tuple[int, int, int, int] = (400, 340, 800, 460)
#: Corner marker top-lefts (each CORNER_SIZE square), white.
CORNERS: List[Tuple[int, int]] = [(0, 0), (CARD_W - CORNER_SIZE, 0), (0, CARD_H - CORNER_SIZE), (CARD_W - CORNER_SIZE, CARD_H - CORNER_SIZE)]


class CalibrationError(ValueError):
    """Raised when a measurement cannot be produced (wrong photo count, card not found)."""


def _calibration_file() -> str:
    """Location of the per-panel file: beside the runtime config (same bind-mount)."""
    cfg = os.getenv('CONFIG_PATH', 'config/config.yaml')
    d = os.path.dirname(cfg) or 'config'
    return os.path.join(d, 'calibration.json')


# =============== STORAGE ===============
def defaults() -> Dict[str, Any]:
    """The canonical empty calibration state (no measurement has been taken)."""
    return {
        'on': False,
        'palette': None,
        'dot_gain': DEFAULT_DOT_GAIN,
        'measured_at': None,
        'photos_used': None,
    }


def current() -> Dict[str, Any]:
    """Read the stored calibration (defaults when absent / unreadable)."""
    path = _calibration_file()
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        merged = defaults()
        merged.update(data)
        return merged
    except (OSError, json.JSONDecodeError, TypeError):
        return defaults()


def save(result: Dict[str, Any]) -> Dict[str, Any]:
    """Persist a measurement (the whole dict, incl. the six measured colours)."""
    result = dict(result)
    result.setdefault('dot_gain', DEFAULT_DOT_GAIN)
    path = _calibration_file()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    return result


def reset() -> None:
    """Remove the stored calibration (the panel falls back to the tuned reference)."""
    try:
        os.remove(_calibration_file())
    except OSError:
        pass


# =============== PHOTO PREPARATION ===============
def open_photo(path: str) -> "Image.Image":
    """Open a calibration photo: HEIF/RW2 handled, EXIF-rotated, resized to the card size."""
    img = Image.open(path)
    # Pillow 9+ auto-applies EXIF orientation on load for most formats.
    img = ImageOps_exif_transpose(img).convert('RGB')
    if img.size != (CARD_W, CARD_H):
        img = img.resize((CARD_W, CARD_H), Image.LANCZOS)
    return img


def ImageOps_exif_transpose(img: "Image.Image") -> "Image.Image":
    from PIL import ImageOps
    return ImageOps.exif_transpose(img)


# =============== CARD RENDERING ===============
def _fill(rects: List[Tuple[int, int, int, int]], color: Tuple[int, int, int], base: "Image.Image") -> None:
    draw = ImageDraw.Draw(base)
    for (x0, y0, x1, y1) in rects:
        draw.rectangle([x0, y0, x1, y1], fill=color)


def _checkerboard(rect: Tuple[int, int, int, int], base: "Image.Image", cell: int = 16) -> None:
    """Fill a rect with a black/white checkerboard (the 2-bit pattern)."""
    x0, y0, x1, y1 = rect
    draw = ImageDraw.Draw(base)
    for yy in range(y0, y1, cell):
        for xx in range(x0, x1, cell):
            shade = ((xx - x0) // cell + (yy - y0) // cell) % 2
            draw.rectangle([xx, yy, min(xx + cell, x1), min(yy + cell, y1)],
                           fill=(255, 255, 255) if shade else (0, 0, 0))


def calibration_card(palette: List[Tuple[int, int, int]]) -> "Image.Image":
    """Render the 800x480 card: six reference colours, black/white pair, checkerboards, corners.

    ``palette`` is the six colours (index order) to *show*; the panel's response to them
    is what a later :func:`measure` reads off the user's photos.
    """
    card = Image.new('RGB', (CARD_W, CARD_H), (255, 255, 255))
    for rect, color in zip(COLOR_CELLS, palette):
        _fill([rect], (int(color[0]), int(color[1]), int(color[2])), card)
    _fill([BLACK_REF], (0, 0, 0), card)
    _fill([WHITE_REF], (255, 255, 255), card)
    _checkerboard(CHECK1, card)
    _checkerboard(CHECK2, card)
    for (cx, cy) in CORNERS:
        _fill([(cx, cy, cx + CORNER_SIZE, cy + CORNER_SIZE)], (255, 255, 255), card)
    return card


# =============== MEASUREMENT ===============
def _cell_mean(img: "Image.Image", rect: Tuple[int, int, int, int]) -> Tuple[int, int, int]:
    """Mean RGB of the central 50% of a cell (ignoring border noise / vignetting)."""
    x0, y0, x1, y1 = rect
    cx0, cy0 = x0 + (x1 - x0) // 4, y0 + (y1 - y0) // 4
    cx1, cy1 = x1 - (x1 - x0) // 4, y1 - (y1 - y0) // 4
    patch = np.asarray(img.crop((cx0, cy0, cx1, cy1)), dtype=np.float64)
    mean = patch.reshape(-1, 3).mean(axis=0)
    return (int(round(mean[0])), int(round(mean[1])), int(round(mean[2])))


def _corner_is_white(img: "Image.Image") -> bool:
    """True when all four corner markers read white (a card is present, not a photo of a photo)."""
    arr = np.asarray(img, dtype=np.int32)
    for (cx, cy) in CORNERS:
        region = arr[cy:cy + CORNER_SIZE, cx:cx + CORNER_SIZE]
        if region.shape[0] < CORNER_SIZE or region.shape[1] < CORNER_SIZE:
            return False
        if int(region.min()) < (255 - CORNER_WHITE_TOL):
            return False
    return True


def _card_present(img: "Image.Image") -> bool:
    """A photographed card must still show the white reference cell and white corners."""
    if not _corner_is_white(img):
        return False
    # The white reference cell must read near-white too (catches the wrong object).
    return _cell_mean(img, WHITE_REF)[0] >= (255 - CORNER_WHITE_TOL * 2)


def measure(photos: List["Image.Image"]) -> Dict[str, Any]:
    """Measure the panel response from 3..8 prepared 800x480 photos of the card.

    Returns the measurement dict: the six colours (index order), dot gain, timestamp and
    the photo count. Raises :class:`CalibrationError` on a bad count or a non-card photo.
    """
    if not MIN_PHOTOS <= len(photos) <= MAX_PHOTOS:
        raise CalibrationError(f"need between {MIN_PHOTOS} and {MAX_PHOTOS} photos, got {len(photos)}")
    for i, photo in enumerate(photos):
        if not _card_present(photo):
            raise CalibrationError(f"photo {i} does not look like the calibration card")

    # Average each colour cell's mean across all photos, then round to 0..255.
    palette: List[List[int]] = []
    for rect in COLOR_CELLS:
        per_photo = [np.asarray(_cell_mean(p, rect), dtype=np.float64) for p in photos]
        combined = np.mean(per_photo, axis=0)
        palette.append([int(round(c)) for c in np.clip(combined, 0, 255)])
    return {
        'on': False,  # the switch is owned by the runtime YAML; applying just stores the result
        'palette': palette,
        'dot_gain': DEFAULT_DOT_GAIN,
        'measured_at': datetime.now().isoformat(timespec='seconds'),
        'photos_used': len(photos),
    }
