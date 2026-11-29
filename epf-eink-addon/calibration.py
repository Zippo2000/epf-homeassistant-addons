# -*- coding: utf-8 -*-
"""Panel colour calibration (FR-038/039/040, Phase 1+2+3).

Measures what a specific Waveshare Spectra-6 panel *actually* displays for the six reference
colours and stores the result as a per-panel ``calibration.json`` so the frame can be rendered
toward the measured palette (Phase 1), optionally corrected by a dither-aware table (Phase 2).

Since 2.11.0 the measurement is **self-aligning** (FR-040): a photo of the card is decoded
(EXIF-transposed, ICC->sRGB, linearised), the card is located **automatically** (pure-NumPy
detection + 8-way placement + CIELAB best-fit), and **partial coverage** of the card is enough
(a >=50%-covered cell counts). Manual four-corner marking remains the fallback (FR-038). The
module is free of any ``app.py`` import so it stays unit-testable; it needs the compiled ``cpy``
module (Phase 2) plus Pillow/numpy.
"""
from __future__ import annotations

import io
import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageCms, ImageDraw, ImageOps

# =============== CONSTANTS ===============
#: Frame buffer size (the Waveshare 7.3" panel resolution).
CARD_W: int = 800
CARD_H: int = 480
#: Default dot gain (upstream 1.4.2 constant); Phase 1 stores it, Phase 2 refines it.
DEFAULT_DOT_GAIN: float = 0.13
#: Photos required for a measurement (upstream 3..8; one photo is not a measurement).
MIN_PHOTOS: int = 3
MAX_PHOTOS: int = 8
#: Photos are decoded, EXIF-transposed and down-scaled to at most this longest side (keeps
#: the in-memory linear array bounded, NFR-011); the card is located geometrically afterwards.
MAX_SIDE: int = 1600
#: Each cell is sampled over the central fraction of its (rectified) area, on a small grid.
CELL_CORE: float = 0.40
SAMPLES: int = 24
#: Accepted input photo formats (pillow-heif is already in requirements.txt for HEIF).
PHOTO_FORMATS: Tuple[str, ...] = ('JPEG', 'PNG', 'WEBP', 'HEIF')
#: The six colours in panel index order.
NAMES: Tuple[str, ...] = ('black', 'white', 'yellow', 'red', 'blue', 'green')
#: The 800x480 card as a 3x3 grid (row-major). Six solid reference cells plus three
#: checkerboards (bottom row) for the dot-gain estimation; slot 4 stays unused, so the
#: 6-colour invariant is preserved. The bottom-left checkerboard is the auto-detection anchor.
CARD_LAYOUT: Tuple[Tuple[str, ...], ...] = (
    ('black', 'white', 'yellow'),
    ('red', 'blue', 'green'),
    ('checker_bw', 'checker_rw', 'checker_yb'),
)
#: Cell-centre must read at most this close to pure white (linear) before a photo is
#: considered overexposed (a photographed panel white rarely reaches 1.0; only a clipped one does).
CLIPPED: float = 0.98
#: The reference-white cell must read at least this bright (linear) or the photo is underexposed.
# A photographed e-paper white in indoor light typically reads ~0.35-0.45 linear, so this floor
# only rejects a genuinely unreadable (near-black) shot — not a dim-but-visible panel (FR-040).
MIN_WHITE: float = 0.20
#: A solid cell's sample spread must stay below this (linear) or a reflection/glare is assumed.
#: A solid-cell spread (90th-10th percentile) above this flags glare; it is a soft warning
#: (reported in the UI) that does NOT by itself make a photo unusable -- the median is robust to
#: a glare spot, so a mildly-glary but otherwise-correct photo still contributes (FR-040).
GLARE: float = 0.22
#: Problem tokens that make a photo unusable (the palette is not reliable). 'glare' is deliberately
#: NOT here -- it is a soft warning the median survives, so a mildly-glary photo still counts.
_BLOCKING = ('overexposed', 'too_dark', 'unexpected')
#: A photo whose six solid cells deviate at most this far (CIELAB) from the PURE reference is
# still a valid card. A real Spectra-6 panel legitimately differs from the built-in reference by
# ~40-55 CIELAB (that is what calibration measures), so this is a loose catastrophic-misread guard,
# not a tolerance; coverage + glare are the real "is this a card" discriminators (FR-040).
UNRECOGNISED: float = 75.0
#: A photo whose solid-cell palette drifts this far (CIELAB, per colour) from the multi-photo
#: median is an outlier and dropped from the average.
OUTLIER: float = 8.0
#: A measured dot gain outside this band is invalid (falls back to the default).
DOT_GAIN_RANGE: Tuple[float, float] = (0.03, 0.25)
#: Per-photo problem tokens the UI maps to human-facing messages (plan section 15.5.1).
BLOCKING: Tuple[str, ...] = ('overexposed', 'too_dark', 'glare', 'unexpected')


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


# =============== PHOTO PREPARATION (FR-040 decode) ===============
def _icc_to_srgb(img: "Image.Image") -> "Image.Image":
    """Map an embedded ICC profile to sRGB (a plain sRGB photo passes through unchanged)."""
    try:
        prof = img.info.get('icc_profile')
        if not prof:
            return img
        src = ImageCms.ImageCmsProfile(io.BytesIO(prof))
        dst = ImageCms.createProfile('sRGB')
        return ImageCms.profileToProfile(img, src, dst, outputMode='RGB')
    except Exception:  # a broken profile must never block a measurement
        return img


def open_photo(data) -> "Image.Image":
    """Decode a calibration photo from an upload (``FileStorage`` / bytes / a path) into an
    EXIF-transposed, ICC->sRGB, down-scaled RGB image (FR-040).

    No blind resize to the card size any more: the card is located *geometrically* in
    :func:`measure`, so a framed/matted/perspective photo is fine. HEIF is handled by the
    already-present pillow-heif import.
    """
    if isinstance(data, Image.Image):
        img = data
    else:
        if isinstance(data, (str, os.PathLike)):          # a file path (str or Path)
            raw = open(data, 'rb').read()
        else:
            raw = getattr(data, 'read', None)
            raw = raw() if callable(raw) else data       # FileStorage / bytes / file object
        img = Image.open(io.BytesIO(raw))
    if getattr(img, 'format', None) == 'HEIF':  # pillow-heif registered the loader
        img = img.convert('RGB')
    img = ImageOps.exif_transpose(img)
    img = _icc_to_srgb(img.convert('RGB'))
    w, h = img.size
    scale = MAX_SIDE / max(w, h)
    if scale < 1.0:
        img = img.resize((int(round(w * scale)), int(round(h * scale))), Image.LANCZOS)
    return img


# =============== CARD RENDERING (3x3, 800x480) ===============
def _fill(rects: List[Tuple[int, int, int, int]], color: Tuple[int, int, int], base: "Image.Image") -> None:
    draw = ImageDraw.Draw(base)
    for (x0, y0, x1, y1) in rects:
        draw.rectangle([x0, y0, x1, y1], fill=color)


def _checkerboard(rect: Tuple[int, int, int, int], base: "Image.Image", cell: int = 12,
                   colours: Tuple[Tuple[int, int, int], Tuple[int, int, int]] = ((0, 0, 0), (255, 255, 255))) -> None:
    """Fill a rect with a two-colour checkerboard (a solid mix reads as the colour mean)."""
    x0, y0, x1, y1 = rect
    draw = ImageDraw.Draw(base)
    for yy in range(y0, y1, cell):
        for xx in range(x0, x1, cell):
            shade = ((xx - x0) // cell + (yy - y0) // cell) % 2
            draw.rectangle([xx, yy, min(xx + cell, x1), min(yy + cell, y1)], fill=colours[shade])


def calibration_card(palette: Optional[List[Tuple[int, int, int]]] = None) -> "Image.Image":
    """Render the 800x480 3x3 card: six reference colours plus three checkerboards.

    ``palette`` is the six colours in panel index order [black, white, yellow, red, blue,
    green]; the bottom row is the (black/white), (red/white) and (yellow/blue) checkerboards
    used to estimate dot gain. When ``palette`` is omitted the built-in reference (``PURE``) is
    used: the card is always drawn from the *known reference* so the measurement can verify the
    photo and recover the panel's response against it.
    the panel response is measured against. The bottom-left (black/white) checkerboard is the
    auto-detection anchor (FR-040).
    """
    p = [tuple(int(c) for c in colour) for colour in (palette if palette is not None else PURE)]
    card = Image.new('RGB', (CARD_W, CARD_H), (255, 255, 255))
    cw, ch = CARD_W // 3, CARD_H // 3
    for r in range(3):
        for c in range(3):
            rect = (c * cw, r * ch, (c + 1) * cw, (r + 1) * ch)
            name = CARD_LAYOUT[r][c]
            if name.startswith('checker_'):
                col_a, col_b = {'checker_bw': (p[0], p[1]), 'checker_rw': (p[3], p[1]), 'checker_yb': (p[2], p[4])}[name]
                # three distinct spatial frequencies (fine/medium/coarse): a colour-independent
                # key the measurement uses to fix the card's orientation (FR-040).
                size = {'checker_bw': 12, 'checker_rw': 20, 'checker_yb': 40}[name]
                _checkerboard(rect, card, cell=size, colours=(col_a, col_b))
            else:
                _fill([rect], p[list(NAMES).index(name)], card)
    return card


# =============== GEOMETRY + DETECTION + MEASUREMENT (FR-040) ===============
def _conv_along(a: np.ndarray, k: np.ndarray, axis: int) -> np.ndarray:
    """Separable 1-D convolution of ``a`` along ``axis`` with a centred kernel (edge-clamped)."""
    r = len(k) // 2
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r, r)
    p = np.pad(a, pad, mode='edge')
    n = a.shape[axis]
    out = np.zeros_like(a, dtype=np.float64)
    for j in range(len(k)):
        sl = [slice(None)] * a.ndim
        sl[axis] = slice(j, j + n)
        out = out + k[j] * p[tuple(sl)]
    return out


def _blur(a: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian blur (separable) of a (H,W) or (H,W,C) array; sigma<=0 returns ``a``."""
    if sigma <= 0:
        return a
    r = max(1, int(round(3 * sigma)))
    x = np.arange(-r, r + 1)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    k = k / k.sum()
    return _conv_along(_conv_along(np.asarray(a, dtype=np.float64), k, 0), k, 1)


def _polygon_area(pts: np.ndarray) -> float:
    x, y = pts[:, 0], pts[:, 1]
    return 0.5 * abs(float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)))


def _around(pts: np.ndarray) -> np.ndarray:
    """Return ``pts`` (4 corners) in counter-clockwise order (winding normalized)."""
    pts = np.asarray(pts, dtype=np.float64)
    x, y = pts[:, 0], pts[:, 1]
    area = 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    return pts[::-1] if area < 0 else pts


def _homography(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """8-parameter DLT homography (h33 fixed to 1) mapping ``src`` -> ``dst`` via a *column*
    vector: ``[u v w] = H @ [x y 1]``, dehomogenise by the 3rd row. ``src``/``dst`` are (N,2)
    with N>=4 non-collinear points (a 4-point fit is exact for a planar mapping)."""
    src = np.asarray(src, dtype=np.float64); dst = np.asarray(dst, dtype=np.float64)
    n = len(src)
    A = np.zeros((2 * n, 8)); b = np.zeros(2 * n)
    for i, ((x, y), (u, v)) in enumerate(zip(src, dst)):
        A[2 * i] = [x, y, 1, 0, 0, 0, -u * x, -u * y]; b[2 * i] = u
        A[2 * i + 1] = [0, 0, 0, x, y, 1, -v * x, -v * y]; b[2 * i + 1] = v
    h = np.linalg.lstsq(A, b, rcond=None)[0]
    return np.array([[h[0], h[1], h[2]], [h[3], h[4], h[5]], [h[6], h[7], 1.0]])


def _auto_corners(lin: np.ndarray) -> Optional[np.ndarray]:
    """Best-effort locate of the card's four corners in a linear-RGB photo (FR-040), returning
    them in photo pixels, or ``None`` when no plausible card region is found. Pure NumPy (no
    OpenCV) so every target arch is supported. The card is the dominant region that differs
    from the (beige/matte) background estimated from the outer border ring; a framed/matted
    card that fails this simply falls back to manual corner marking in the UI."""
    H, W = lin.shape[0], lin.shape[1]
    border = np.concatenate([lin[0:2].reshape(-1, 3), lin[-2:].reshape(-1, 3),
                             lin[:, 0:2].reshape(-1, 3), lin[:, -2:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    diff = np.linalg.norm(lin - bg, axis=-1)
    mask = diff > 0.10
    if int(mask.sum()) < 0.02 * H * W:
        return None
    ys, xs = np.where(mask)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    if (x1 - x0) < 0.15 * W or (y1 - y0) < 0.15 * H:
        return None
    fill = float(mask.sum()) / ((x1 - x0) * (y1 - y0) or 1)
    if fill < 0.40:  # scattered foreground (wood grain, reflections) rather than a solid card
        return None
    return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], dtype=np.float64)


def _cells(lin: np.ndarray, blurred: np.ndarray, H: np.ndarray, coverage: float = 0.5) -> Dict[str, Tuple]:
    """Read the central core of each of the 9 grid cells through homography ``H`` (card-unit
    0..1 -> photo px); a cell counts when >=``coverage`` of its sample points are in-frame
    (FR-040 partial coverage). Returns ``{name: (median|None, coverage, spread|None, freq|None)}``
    where ``freq`` is a spatial-frequency score (higher for a finer checkerboard) used to fix
    orientation."""
    W, Hh = lin.shape[1], lin.shape[0]
    offs = np.linspace(0.5 - CELL_CORE / 2, 0.5 + CELL_CORE / 2, SAMPLES)
    out: Dict[str, Tuple] = {}
    for r in range(3):
        for c in range(3):
            name = CARD_LAYOUT[r][c]
            du, dv = np.meshgrid(offs, offs)
            P = np.column_stack([(c + du.ravel()) / 3.0, (r + dv.ravel()) / 3.0, np.ones(du.size)])
            Q = (H @ P.T).T  # [x,y,1] -> H @ [x,y,1] (DLT column-vector convention)
            x = np.round(Q[:, 0] / Q[:, 2]).astype(int).reshape(du.shape)
            y = np.round(Q[:, 1] / Q[:, 2]).astype(int).reshape(du.shape)
            valid = (x >= 0) & (x < W) & (y >= 0) & (y < Hh)
            cov = float(valid.mean())
            if cov < coverage or not valid.any():
                out[name] = (None, cov, None, None)
                continue
            xs = np.clip(x, 0, W - 1)
            ys = np.clip(y, 0, Hh - 1)
            grid = blurred[ys, xs]  # (SAMPLES,SAMPLES,3); edge points clamped into the frame
            vals = grid[valid]
            spread = float((np.percentile(vals, 90, axis=0) - np.percentile(vals, 10, axis=0)).max())
            # Frequency = number of horizontal luminance transitions across the cell (a finer
            # checker has more of them); independent of amplitude and pixel scale, so it orders
            # the three checkerboards cleanly (FR-040 orientation key).
            lum = grid.mean(axis=2)                       # (SAMPLES, SAMPLES)
            d = lum - lum.mean(axis=1, keepdims=True)    # row-centred
            trans = (np.abs(np.diff(np.sign(d), axis=1)) > 0).sum()
            freq = float(trans)
            out[name] = (np.median(vals, axis=0), cov, spread, freq)
    return out


def _dot_gain(rel: Dict[str, float]) -> Optional[float]:
    """Dot gain from the two (colour, white) checkerboards, clamped to :data:`DOT_GAIN_RANGE`;
    ``None`` when the checker reading is degenerate (falls back to the default)."""
    measured: List[float] = []
    spread: List[float] = []
    for colour in ('black', 'red'):
        measured.append(rel[(colour, 'white')] - (rel[colour] + rel['white']) / 2)
        spread.append(2 * (rel[colour] - rel['white']))
    measured = np.asarray(measured, dtype=np.float64); spread = np.asarray(spread, dtype=np.float64)
    denom = float((spread * spread).sum())
    if denom <= 0:
        return None
    g = float((measured * spread).sum() / denom)
    if g < DOT_GAIN_RANGE[0] or g > DOT_GAIN_RANGE[1]:
        return None
    return g


def _expected_lab() -> np.ndarray:
    """CIELAB of the six pure reference colours (NAMES order) -- the order-recognition target."""
    return _lab(_to_linear(np.asarray(PURE, dtype=np.float64) / 255.0))


def _read_photo(lin: np.ndarray, corners: Optional[np.ndarray]) -> Dict[str, Any]:
    """Read one photo: if ``corners`` are missing, detect the card automatically; then try all
    8 placements of the 4 corners and keep the one whose six solid colours are closest (CIELAB)
    to the reference order (FR-040). Returns the per-photo report dict."""
    report: Dict[str, Any] = {'problems': [], 'coverage': {}, 'fit': None, 'glare': None,
                             'white_level': None, 'dot_gain': None, 'palette': None,
                             'uncovered': []}
    if corners is None:
        corners = _auto_corners(lin)
        if corners is None:
            report['problems'].append('auto_failed')
            return report
    elif not np.isfinite(np.asarray(corners, dtype=np.float64)).all():
        report['problems'].append('corners')
        return report
    ppd = max(0.5, np.sqrt(_polygon_area(np.asarray(corners, float)) / (CARD_W * CARD_H)))
    blurred = _blur(lin, max(1.0, ppd))
    card_pts = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    pts = _around(np.asarray(corners, dtype=np.float64))
    candidates: List[Tuple[float, float, float, Dict[str, float], Dict[str, Tuple]]] = []
    for start in range(4):
        for turn in (1, -1):
            placed = pts[[(start + turn * i) % 4 for i in range(4)]]
            try:
                H = _homography(card_pts, placed)
            except np.linalg.LinAlgError:
                continue
            if not np.isfinite(H).all():
                continue
            cells = _cells(lin, blurred, H)
            if any(cells[k][1] < 0.5 for k in NAMES + ('checker_bw', 'checker_rw')):
                continue
            white = cells['white'][0]
            if white is None or white.min() <= 0.05:
                continue
            rel_vec = np.stack([cells[n][0] / white for n in NAMES])  # (6,3) relative, white=1
            if not np.isfinite(rel_vec).all():
                continue
            rel: Dict[str, float] = {n: float(rel_vec[i].mean()) for i, n in enumerate(NAMES)}
            rel[('black', 'white')] = float((cells['checker_bw'][0] / white).mean())
            rel[('red', 'white')] = float((cells['checker_rw'][0] / white).mean())
            lab = _lab(rel_vec)
            diff = float(np.sqrt(((lab - _expected_lab()) ** 2).sum(axis=-1)).mean())
            # Orientation key (FR-040, palette-agnostic): on ANY panel the white cell is the
            # BRIGHTEST solid region and the black cell the DARKEST, independent of the palette
            # (a CIELAB fit to the PURE reference fails for exactly the non-PURE panels calibration
            # is for, and checkerboard spatial frequency is noise-dominated on a real e-paper
            # photo, so neither is used to fix orientation). Only the correctly-oriented placement
            # has white at its brightest AND black at its darkest; score each placement by how
            # strongly that holds -- it fixes rotation and the left-right mirror at once.
            lumv = {}
            for n in NAMES:
                srgb = _to_srgb(np.clip(cells[n][0], 0.0, 1.0))
                lumv[n] = float(0.2126 * srgb[0] + 0.7152 * srgb[1] + 0.0722 * srgb[2])
            w = lumv['white']; b = lumv['black']
            others_max = max(lumv[n] for n in NAMES if n != 'white')
            others_min = min(lumv[n] for n in NAMES if n != 'black')
            orient = (w - others_max) + (others_min - b)
            candidates.append((orient, -diff, diff, rel, cells))
    if not candidates:
        report['problems'].append('unrecognised')
        return report
    # most-in-frequency-order wins; the CIELAB fit only breaks near-ties (both palette-dependent).
    _, _, diff, rel, cells = max(candidates, key=lambda t: (t[0], t[1]))
    report['fit'] = diff
    abs_vec = np.stack([cells[n][0] for n in NAMES])  # (6,3) absolute linear means, panel index order
    srgb = _to_srgb(np.clip(abs_vec, 0.0, 1.0))
    report['palette'] = [[int(round(c)) for c in np.clip(row * 255.0, 0, 255)] for row in srgb]
    report['white_level'] = float(cells['white'][0].mean())  # absolute brightness of the reference white
    report['glare'] = max(float(cells[n][2] or 0.0) for n in NAMES)
    report['dot_gain'] = _dot_gain(rel)
    report['uncovered'] = [n for n in CARD_LAYOUT_FLAT if cells[n][1] < 0.5]
    for n in NAMES:
        report['coverage'][n] = cells[n][1]
    if report['white_level'] > CLIPPED:
        report['problems'].append('overexposed')
    if report['white_level'] < MIN_WHITE:
        report['problems'].append('too_dark')
    if report['glare'] > GLARE:
        report['problems'].append('glare')
    if diff > UNRECOGNISED:
        report['problems'].append('unexpected')
    return report


def measure(photos: List[Any], corners: Optional[List[Optional[np.ndarray]]] = None) -> Dict[str, Any]:
    """Measure the panel from 3..8 photos of the card. Each photo is a PIL Image or (H,W,3)
    array (sRGB 0..255); it is linearised internally. ``corners`` optionally supplies, per
    photo, four (x,y) card corners; when ``None`` the card is located automatically (FR-040).

    Returns ``{usable, palette, dot_gain, measured_at, photos_used, photos:[...]}`` where each
    photo entry carries its ``problems`` tokens + coverage (the UI maps them to messages).
    Raises :class:`CalibrationError` only for a malformed count (the route maps that to 400).
    """
    if not MIN_PHOTOS <= len(photos) <= MAX_PHOTOS:
        raise CalibrationError(f"need between {MIN_PHOTOS} and {MAX_PHOTOS} photos, got {len(photos)}")
    photos_used = 0
    results: List[Dict[str, Any]] = []
    dot_gains: List[float] = []
    for i, photo in enumerate(photos):
        arr = np.asarray(photo, dtype=np.float64)
        if arr.ndim == 3 and arr.shape[2] == 3:
            lin = _to_linear(np.clip(arr, 0, 255) / 255.0)
        else:
            lin = _to_linear(np.clip(arr, 0, 1.0))
        c = None if corners is None else corners[i]
        rep = _read_photo(lin, c)
        # A photo contributes when its palette is reliable: the reference white is in range and the
        # recognition fit is sane. 'glare' (a cell's spread is wide) is a soft warning only -- the
        # median is robust to a glare spot, so such a photo still counts (FR-040). Blocking tokens
        # are overexposed / too_dark / unexpected (a missing palette means auto_failed/corners too).
        usable = rep['palette'] is not None and not any(t in _BLOCKING for t in rep['problems'])
        rep['usable'] = usable   # the UI reads this per-photo flag (2.11.3); glare-only => still usable
        if usable:
            photos_used += 1
            rep['excluded'] = False
            if rep['dot_gain'] is not None:
                dot_gains.append(rep['dot_gain'])
        else:  # auto_failed / corners / unrecognised / a blocking or warning condition
            rep['excluded'] = True
        results.append(rep)
    # median across the usable photos, with an outlier pass (per-colour CIELAB drift).
    palette = _median_palette(results)
    dot_gain = float(np.median(dot_gains)) if dot_gains else DEFAULT_DOT_GAIN
    return {
        'usable': photos_used >= MIN_PHOTOS,
        'on': False,
        'palette': palette,
        'dot_gain': dot_gain,
        'measured_at': datetime.now().isoformat(timespec='seconds'),
        'photos_used': photos_used,
        'photos': results,
    }


def _median_palette(results: List[Dict[str, Any]]) -> List[List[int]]:
    """Median of the usable photos' six absolute colours (0..255), dropping any photo whose mean
    per-colour CIELAB drift from the median exceeds OUTLIER; falls back to the pure palette."""
    used = [r for r in results if not r.get('excluded') and r['palette'] is not None]
    if not used:
        return [[int(round(c)) for c in PURE[i]] for i in range(6)]
    mat = np.stack([np.asarray(r['palette'], dtype=np.float64) / 255.0 for r in used])  # (K,6,3) sRGB 0..1
    med = np.median(mat, axis=0)
    lab = _lab(_to_linear(med))  # (6,3) CIELAB of the (sRGB) median
    keep = []
    for row in mat:
        drift = float(np.sqrt(((_lab(_to_linear(np.asarray(row, dtype=np.float64))) - lab) ** 2).sum(axis=-1)).mean())
        if drift <= OUTLIER:
            keep.append(row)
    if keep:
        med = np.median(np.stack(keep, axis=0), axis=0)
    return [[int(round(c)) for c in np.clip(med[i] * 255.0, 0, 255)] for i in range(6)]


# The nine cell names flattened (for the report's coverage/uncovered lists).
CARD_LAYOUT_FLAT: Tuple[str, ...] = tuple(name for row in CARD_LAYOUT for name in row)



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
# Linear-light threshold for the inverse transform (linear -> sRGB); note it is NOT the same
# value as the sRGB -> linear threshold (0.04045). Using 0.04045 here silently inflates every
# dark channel (a linear value in 0.003..0.04 takes the 12.92*c branch instead of the power
# branch), which is exactly the class of bug that made a dark card colour read as a midtone.
_SRGB_PIECE_INV = 0.0031305


def _to_linear(c: np.ndarray) -> np.ndarray:
    """sRGB 0..1 to linear light 0..1 (vectorized)."""
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= _SRGB_PIECE, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _to_srgb(c: np.ndarray) -> np.ndarray:
    """Linear light 0..1 back to sRGB 0..1 (vectorized) — the inverse of :func:`_to_linear`.
    The measured palette must be reported in sRGB (what the dither's reference colours are),
    not as linear light, or a midtone reads ~30 units too low."""
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= _SRGB_PIECE_INV, 12.92 * c, 1.055 * c ** (1.0 / 2.4) - 0.055)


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
