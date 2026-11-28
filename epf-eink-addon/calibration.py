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
        'dot_gain': _estimate_dot_gain(photos),
        'measured_at': datetime.now().isoformat(timespec='seconds'),
        'photos_used': len(photos),
    }


# =============== PHASE 2 (FR-039): dot gain + correction table ===============
#: The six *pure* colours in panel index order [black, white, yellow, red, blue, green],
#: 0..255. The correction model dithers against these and maps its result onto the
#: firmware colour codes; the measured palette (Phase 1) shapes the *shown* model only.
PURE: np.ndarray = np.array([[0, 0, 0], [255, 255, 255], [255, 255, 0], [255, 0, 0], [0, 0, 255], [0, 255, 0]], dtype=np.uint8)

#: Correction-table settings when the user has not tuned them: the whole correction,
#: the photo's own chroma, no warmth or tint shift (upstream ``CC_NEUTRAL``).
NEUTRAL_TABLE: Dict[str, float] = {'strength': 1.0, 'chroma': 1.0, 'warmth': 0.0, 'tint': 0.0}

#: sRGB 0..1 -> linear light 0..1.
_SRGB_PIECE = 0.04045


def _to_linear(c: np.ndarray) -> np.ndarray:
    """sRGB 0..1 to linear light 0..1 (vectorized)."""
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= _SRGB_PIECE, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# Linear sRGB -> CIE XYZ (D65) matrix and the D65 white point, for the CIELAB conversions.
_XYZ = np.array([[0.4124, 0.3576, 0.1805],
                 [0.2126, 0.7152, 0.0722],
                 [0.0193, 0.1192, 0.9505]])
_D65 = np.array([0.95047, 1.0, 1.08883])


def _lab(lin: np.ndarray) -> np.ndarray:
    """CIELAB (L, a, b) of linear-light RGB (vectorized)."""
    lin = np.asarray(lin, dtype=np.float64)
    xyz = lin @ _XYZ.T / _D65
    k = (6.0 / 29.0) ** 3
    f = np.where(xyz > k, np.cbrt(xyz), xyz / (3.0 * (6.0 / 29.0) ** 2) + 4.0 / 29.0)
    return np.stack([116.0 * f[..., 1] - 16.0,
                     500.0 * (f[..., 0] - f[..., 1]),
                     200.0 * (f[..., 1] - f[..., 2])], axis=-1)


def _estimate_dot_gain(photos: List["Image.Image"]) -> float:
    """Estimate the panel's dot gain from the two black/white checkerboards, or fall back.

    A 50% black/white dither should read a linear luminance of 0.5 with no gain; the panel
    steals ``gain`` of each white dot's area to the adjacent non-white dots, so a darker
    reading means ``gain ~= 1 - 2*measured``. Clamped to a sane band; a clean reading that
    falls outside it (or a region that is not a valid checker) reverts to the default.
    """
    estimates: List[float] = []
    for photo in photos:
        arr = np.asarray(photo, dtype=np.float64)
        for rect in (CHECK1, CHECK2):
            x0, y0, x1, y1 = rect
            region = arr[y0 + 20:y1 - 20, x0 + 20:x1 - 20]  # trim borders / corner bleed
            if region.size == 0:
                continue
            luma = _to_linear(region[..., 0] / 255.0) * 0.2126 \
                + _to_linear(region[..., 1] / 255.0) * 0.7152 \
                + _to_linear(region[..., 2] / 255.0) * 0.0722
            m = float(luma.mean())
            # a real 50% checker reads roughly in [0.35, 0.55] linear; outside that the
            # photo is not a clean checker, so this region contributes nothing
            if 0.30 <= m <= 0.56:
                estimates.append(1.0 - 2.0 * m)
    if not estimates:
        return DEFAULT_DOT_GAIN
    g = float(np.median(estimates))
    return float(np.clip(g, 0.05, 0.25))


# ---- correction table: forward model, LUT, smoothing, Gauss-Newton (NumPy port) ----


def _forward_indices(img: np.ndarray, method: str) -> np.ndarray:
    """Dither a (H,W,3) uint8 patch with the matching Cython ditherer and recover the 6-way
    index of each output pixel (nearest of the six pure colours). Returns (H,W) uint8.

    Reusing the compiled ditherer for the table's forward pass keeps the *model* consistent
    with the actual render path; ``palette=None`` so it dithers against the built-in reference
    (byte-identical to the uncalibrated path) exactly as Phase 1 established.
    """
    import cpy  # lazy: keeps calibration.py importable without the compiled module
    if method == 'atkinson':
        out = cpy.convert_image_atkinson(img, palette=None)
    else:
        out = cpy.convert_image(img, palette=None)
    out = np.asarray(out, dtype=np.float64)
    d = np.stack([((out - p) ** 2).sum(axis=-1) for p in PURE], axis=0)  # (6, H, W)
    return d.argmin(axis=0).astype(np.uint8)


def _panel_mean(idx: np.ndarray, pal_lin: np.ndarray, gain: float, crop: int) -> np.ndarray:
    """Mean *linear* RGB of patches ``idx`` (P,H,W) as the panel shows them.

    Each edge between a white dot and a non-white dot moves ``gain`` of the pixel's area to
    that colour (the dot-gain edge model); ``crop`` trims the dither's first rows/columns where
    its error has not built up yet. Returns (P, 3).
    """
    lin = pal_lin[idx]  # (P, H, W, 3)
    white = (idx == 1)  # WHITE index in PURE order
    for axis in (1, 2):
        n = idx.shape[axis]
        a = np.take(idx, np.arange(n - 1), axis=axis)
        b = np.take(idx, np.arange(1, n), axis=axis)
        wa = np.take(white, np.arange(n - 1), axis=axis)
        wb = np.take(white, np.arange(1, n), axis=axis)
        to_first = (wa & ~wb)[..., None] * gain * (pal_lin[b] - pal_lin[1])
        to_second = (wb & ~wa)[..., None] * gain * (pal_lin[a] - pal_lin[1])
        first, second = [(0, 0)] * 4, [(0, 0)] * 4
        first[axis], second[axis] = (0, 1), (1, 0)
        lin = lin + np.pad(to_first, first) + np.pad(to_second, second)
    return lin[:, crop:-crop, crop:-crop].mean(axis=(1, 2))


def _trilinear(table: np.ndarray, rgb: np.ndarray) -> np.ndarray:
    """Look a (G,G,G,3) table up at 0..255 colours ``rgb`` (..., 3); returns (..., 3)."""
    g = table.shape[0]
    t = np.clip(np.asarray(rgb, dtype=np.float64) / 255.0 * (g - 1), 0.0, g - 1 - 1e-9)
    i = t.astype(np.int64)
    f = t - i
    out = 0.0
    for dr in (0, 1):
        for dg in (0, 1):
            for db in (0, 1):
                w = ((f[..., 0] if dr else 1.0 - f[..., 0])
                      * (f[..., 1] if dg else 1.0 - f[..., 1])
                      * (f[..., 2] if db else 1.0 - f[..., 2]))
                out = out + w[..., None] * table[i[..., 0] + dr, i[..., 1] + dg, i[..., 2] + db]
    return out


def _smooth_table(table: np.ndarray, sigma: float = 0.7) -> np.ndarray:
    """Gaussian smoothing of a (G,G,G,3) table along its colour axes, edges extended."""
    r = 2
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma ** 2))
    k /= k.sum()
    g = table.shape[0]
    for axis in range(3):
        pad = [(0, 0)] * 4
        pad[axis] = (r, r)
        p = np.pad(table, pad, mode='edge')
        table = sum(k[j] * np.take(p, np.arange(j, j + g), axis=axis) for j in range(2 * r + 1))
    return table


def _build_table(method: str, measured_palette, dot_gain: float, chroma: float, warmth: float,
                  tint: float, strength: float,
                  grid: int = 17, patch: int = 40, crop: int = 6, chunk: int = 256,
                  iters: int = 40) -> np.ndarray:
    """Build the (grid,grid,grid,3) correction table (upstream ``_build_classic_table`` ported to
    NumPy, no Numba). The forward pass dithers a uniform patch of every grid colour with the
    *matching* Cython ditherer and models the panel's shown colour in CIELAB (chunked so the
    ``pal_lin[idx]`` expansion stays bounded, NFR-011); the table is the inverse (damped
    Gauss-Newton) of that forward model at the input colour's own lightness, hue and chroma
    plus the warmth/tint adjustments, then smoothed.
    """
    pal_lin = _to_linear(np.asarray(measured_palette, dtype=np.float64) / 255.0)
    levels = np.linspace(0, 255, grid)
    grid_rgb = np.stack(np.meshgrid(levels, levels, levels, indexing='ij'), -1).reshape(-1, 3)

    # Forward: how the chosen ditherer's patch of each grid colour looks on the panel.
    idx = np.empty((len(grid_rgb), patch, patch), dtype=np.uint8)
    for k, colour in enumerate(grid_rgb):
        idx[k] = _forward_indices(np.full((patch, patch, 3), int(round(colour[0])), dtype=np.uint8)
                                 * 0 + np.round(colour).astype(np.uint8)[None, None, :], method)
    mean = np.concatenate([_panel_mean(idx[i:i + chunk], pal_lin, float(dot_gain), crop)
                          for i in range(0, len(idx), chunk)])
    shown = _lab(mean).reshape(grid, grid, grid, 3)

    # Wanted: classic's own lightness, the colour's hue/chroma measured from the grey the panel
    # shows at that lightness, then the chroma multiplier and the warmth/tint offsets.
    want = _lab(_to_linear(grid_rgb / 255.0))
    want[:, 0] = shown.reshape(-1, 3)[:, 0]
    want[:, 1:] *= chroma
    diagonal = np.arange(grid)
    grey = shown[diagonal, diagonal, diagonal]
    grey_l = np.maximum.accumulate(grey[:, 0])
    want[:, 1] += np.interp(want[:, 0], grey_l, grey[:, 1]) + tint
    want[:, 2] += np.interp(want[:, 0], grey_l, grey[:, 2]) + warmth

    # Inverse: damped Gauss-Newton on the interpolated forward table, staying close to the input.
    stay = 0.01
    c = grid_rgb.copy()
    eye = np.eye(3)
    for _ in range(iters):
        err = want - _trilinear(shown, c)
        jac = np.empty((len(c), 3, 3))
        for k in range(3):
            h = np.zeros(3)
            h[k] = 6.0
            jac[:, :, k] = (_trilinear(shown, c + h) - _trilinear(shown, c - h)) / 12.0
        jt = np.transpose(jac, (0, 2, 1))
        rhs = (jt @ err[..., None])[..., 0] - stay * (c - grid_rgb)
        step = np.linalg.solve(jt @ jac + (stay + 0.05) * eye, rhs[..., None])[..., 0]
        c = np.clip(c + np.clip(step, -24, 24), 0, 255)
    return _smooth_table(c.reshape(grid, grid, grid, 3))


def build_table(method: str, measured_palette, dot_gain: float, table_params: Dict[str, float]) -> np.ndarray:
    """Public entry point: build the correction table for the given settings. The *caller* is
    responsible for caching (LRU) so a table is built once per unique setting set (PER-004).
    ``table_params`` holds any of ``NEUTRAL_TABLE``'s keys (strength/chroma/warmth/tint).
    """
    p = dict(NEUTRAL_TABLE)
    p.update(table_params or {})
    return _build_table(method, measured_palette, dot_gain,
                        float(p['chroma']), float(p['warmth']), float(p['tint']), float(p['strength']))


def correct_image(img, table: np.ndarray, strength: float):
    """Pre-correct an RGB image (PIL or (H,W,3) array, 0..255) with a table: ``out = img +
    strength*(trilinear(table, img) - img)``. Returns a (H,W,3) uint8 array. A strength <= 0
    (no table) returns the image unchanged, so a missing table degrades to the Phase-1 path.
    """
    rgb = np.asarray(img, dtype=np.float64)
    if strength <= 0 or table is None:
        return np.clip(rgb, 0, 255).astype(np.uint8)
    corrected = rgb + float(strength) * (_trilinear(table, rgb) - rgb)
    return np.clip(np.round(corrected), 0, 255).astype(np.uint8)
