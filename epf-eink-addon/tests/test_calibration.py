# -*- coding: utf-8 -*-
"""FR-038 (Phase 1) - the additive calibration palette parameter.

Two things must hold for the very first calibration step:
  * ADDITIVE: an uncalibrated render (``palette=None``) is byte-identical to the
    pre-calibration path, i.e. it still uses the hand-tuned reference palette.
  * EFFECTIVE: passing a *different* 6x3 palette actually changes the dithered
    output, and the output only ever contains colours from that palette.
This module drives the compiled ``cpy`` module directly (it is available in the
test image, exactly like ``app.py`` imports it).
"""
import numpy as np
import pytest
import io
import json
import pathlib

import cpy
import calibration
from PIL import Image

# shorthand for the calibration module, used by the Phase 2 tests
cal = calibration


def _gradient(width=40, height=24):
    """A deterministic 8-bit RGB test frame (no randomness -> stable expectations)."""
    xs = np.linspace(0, 255, width, dtype=np.uint8)
    ys = np.linspace(0, 255, height, dtype=np.uint8)
    xx, yy = np.meshgrid(xs, ys)
    r = xx
    g = yy
    b = (255 - xx).astype(np.uint8)
    return np.stack([r, g, b], axis=2)


# _PALETTE_B uses genuinely *different* hue values (not a reordering) so an effective
# palette must change the render; A is the tuned reference set.
_PALETTE_A = [[0, 0, 0], [255, 255, 255], [255, 243, 56], [191, 0, 0], [100, 64, 255], [67, 138, 28]]
_PALETTE_B = [[0, 0, 0], [255, 255, 255], [255, 200, 0], [255, 0, 0], [0, 0, 255], [0, 255, 0]]


def _unique_colors(arr):
    """Return the set of unique (r,g,b) tuples in an HxWx3 uint8 array."""
    return {tuple(int(v) for v in row) for row in np.unique(arr.reshape(-1, 3), axis=0)}


class TestAdditivePaletteGuard:
    def test_default_path_uses_only_reference_colors(self):
        """palette=None (the uncalibrated default) must only emit reference colours."""
        out = cpy.convert_image(_gradient(), '', 1.0, None)
        colors = _unique_colors(out)
        assert len(colors) <= 6
        # Every emitted colour must be (within rounding) one of the reference hues.
        for c in colors:
            assert any(_close(c, ref) for ref in _PALETTE_A), f"unexpected colour {c}"

    def test_none_equals_omitted(self):
        """Omitting the palette (old call signature) is identical to passing None."""
        img = _gradient()
        assert np.array_equal(cpy.convert_image(img, '', 1.0), cpy.convert_image(img, '', 1.0, None))
        assert np.array_equal(
            cpy.convert_image_atkinson(img, '', 1.0), cpy.convert_image_atkinson(img, '', 1.0, None)
        )


def _palette_set(palette):
    return {tuple(int(v) for v in row) for row in palette}


class TestPaletteEffective:
    def test_floyd_respects_palette(self):
        a = cpy.convert_image(_gradient(), '', 1.0, _PALETTE_A)
        b = cpy.convert_image(_gradient(), '', 1.0, _PALETTE_B)
        assert not np.array_equal(a, b), "different palettes must render differently"
        assert _unique_colors(a) <= _palette_set(_PALETTE_A), "output must stay inside palette A"
        assert _unique_colors(b) <= _palette_set(_PALETTE_B), "output must stay inside palette B"

    def test_atkinson_respects_palette(self):
        a = cpy.convert_image_atkinson(_gradient(), '', 1.0, _PALETTE_A)
        b = cpy.convert_image_atkinson(_gradient(), '', 1.0, _PALETTE_B)
        assert not np.array_equal(a, b)
        assert _unique_colors(a) <= _palette_set(_PALETTE_A)
        assert _unique_colors(b) <= _palette_set(_PALETTE_B)


def _close(a, b, tol=2):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def _panel_sim(card, scale=0.9, noise=2.0, seed=0):
    """Simulate photographing the card on a panel: a uniform dimming + small per-pixel noise, so
    the reference white reads below 1.0 (a real photographed e-paper never clips to pure white).
    Returns the "photo" as a PIL image (same size as the card)."""
    rng = np.random.RandomState(seed)
    a = np.asarray(card, dtype=np.float64) * scale
    a = a + rng.uniform(0, noise, a.shape)
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


# =============== calibration module (FR-038 / FR-039) ===============
# A distinct 6-colour reference (index order) used to rebuild the card and verify
# the measurement returns exactly what was drawn.
_REF_PALETTE = [(10, 20, 30), (240, 230, 220), (250, 200, 10), (180, 40, 40), (60, 80, 230), (40, 160, 90)]


@pytest.fixture
def cal_home(tmp_path, monkeypatch):
    """Point calibration.json at an isolated temp config dir (never the repo's)."""
    monkeypatch.setenv('CONFIG_PATH', str(tmp_path / 'config.yaml'))
    return tmp_path


class TestCalibrationStorage:
    def test_defaults_when_absent(self, cal_home):
        state = calibration.current()
        assert state['on'] is False
        assert state['palette'] is None
        assert state['dot_gain'] == calibration.DEFAULT_DOT_GAIN

    def test_save_then_current(self, cal_home):
        result = calibration.defaults()
        result['on'] = True
        result['palette'] = [list(c) for c in _REF_PALETTE]
        result['measured_at'] = '2026-11-28T12:00:00'
        result['photos_used'] = 3
        calibration.save(result)
        loaded = calibration.current()
        assert loaded['palette'] == [list(c) for c in _REF_PALETTE]
        assert loaded['measured_at'] == '2026-11-28T12:00:00'
        assert loaded['photos_used'] == 3

    def test_reset_clears(self, cal_home):
        calibration.save({'on': True, 'palette': [list(c) for c in _REF_PALETTE]})
        calibration.reset()
        assert calibration.current()['palette'] is None


class TestCalibrationMeasure:
    def test_round_trip(self, cal_home):
        """Measuring a (simulated) photo of the PURE reference card recovers its displayed colours."""
        card = calibration.calibration_card()
        assert card.size == (calibration.CARD_W, calibration.CARD_H)
        photo = _panel_sim(card, scale=0.9)
        result = calibration.measure([photo, photo, photo])
        assert result['usable'] is True and result['photos_used'] == 3
        expected = [[round(c * 0.9) for c in col] for col in calibration.PURE]
        for got, want in zip(result['palette'], expected):
            assert _close(got, want, tol=15), f"measured {got} != expected {want}"

    def test_too_few_photos(self, cal_home):
        card = calibration.calibration_card(_REF_PALETTE)
        with pytest.raises(calibration.CalibrationError):
            calibration.measure([card, card])  # 2 < MIN_PHOTOS(3)

    def test_too_many_photos(self, cal_home):
        card = calibration.calibration_card(_REF_PALETTE)
        with pytest.raises(calibration.CalibrationError):
            calibration.measure([card] * 9)  # 9 > MAX_PHOTOS(8)

    def test_rejects_non_card_photo(self, cal_home):
        """A non-card photo (no recognisable 3x3 card) makes the measurement unusable (no raise)."""
        card = calibration.calibration_card()
        photo = _panel_sim(card, scale=0.9)
        not_a_card = np.full((calibration.CARD_H, calibration.CARD_W, 3), (180, 40, 40), dtype=np.uint8)
        result = calibration.measure([photo, photo, not_a_card])
        assert result['usable'] is False  # only 2 of 3 photos are usable

    def test_card_shape(self, cal_home):
        card = calibration.calibration_card(_REF_PALETTE)
        assert card.mode == 'RGB' and card.size == (800, 480)


class TestCalibrationGeometry:
    """FR-040: a framed / rotated / perspective card is measurable from its 4 corners (the fix
    for the old blind-resize 400), auto-detect on a uniform background, and the robustness guards."""

    def _card_photo(self, scale=0.9):
        return _panel_sim(calibration.calibration_card(), scale=scale)

    def test_rotated_framed_card_explicit_corners(self, cal_home):
        """A card rotated 90 degrees inside a matte frame, measured from its 4 marked corners."""
        photo = self._card_photo(scale=0.95).rotate(-90, expand=True)  # 480x800
        canvas = Image.new('RGB', (1000, 1200), (160, 150, 130))
        ox, oy = (1000 - photo.width) // 2, (1200 - photo.height) // 2
        canvas.paste(photo, (ox, oy))
        corners = np.array([[ox, oy], [ox + photo.width, oy],
                             [ox + photo.width, oy + photo.height], [ox, oy + photo.height]], float)
        lin = calibration._to_linear(np.clip(np.asarray(canvas) / 255.0, 0, 1.0))
        rep = calibration._read_photo(lin, corners)
        assert rep['palette'] is not None, f"rotated+framed card must be measurable: {rep['problems']}"
        assert 'unexpected' not in rep['problems']
        for got, want in zip(rep['palette'], [[round(c * 0.95) for c in col] for col in calibration.PURE]):
            assert _close(got, want, tol=15), f"measured {got} != {want}"

    def test_homography_maps_corners(self, cal_home):
        """The 8-parameter homography maps the card's 4 corners exactly onto the marked photo
        corners — the geometry that lets a perspective/matted card be read from its corners."""
        src = np.array([[0, 0], [800, 0], [800, 480], [0, 480]], float)
        dst = np.array([[300, 200], [1100, 180], [1050, 650], [250, 600]], float)
        H = calibration._homography(src, dst)
        pts = np.hstack([src, np.ones((4, 1))])  # (4,3)
        mapd = (H @ pts.T).T  # (4,3) -> dehomogenise by the 3rd row
        mapd = mapd[:, :2] / mapd[:, 2:3]
        assert np.allclose(mapd, dst, atol=2.0), f"corners do not map onto the marked corners: {mapd}"

    def test_auto_detect_on_uniform_background(self, cal_home):
        """On a uniform (beige) background the card's 4 corners are located automatically."""
        photo = self._card_photo(scale=0.95).rotate(-90, expand=True)
        canvas = Image.new('RGB', (1000, 1200), (160, 150, 130))
        canvas.paste(photo, ((1000 - photo.width) // 2, (1200 - photo.height) // 2))
        lin = calibration._to_linear(np.clip(np.asarray(canvas) / 255.0, 0, 1.0))
        corners = calibration._auto_corners(lin)
        assert corners is not None, "auto-detect should find the card on a uniform background"
        rep = calibration._read_photo(lin, corners)
        assert rep['palette'] is not None

    def test_median_rejects_outlier_photo(self, cal_home):
        """One wildly-different photo is dropped by the per-colour CIELAB outlier pass."""
        good = [_panel_sim(calibration.calibration_card(), scale=0.9, seed=s) for s in (0, 1, 2)]
        bad = Image.fromarray((np.asarray(calibration.calibration_card(), dtype=np.float64) * 0.25).clip(0, 255).astype('uint8'))
        result = calibration.measure(good + [bad])
        assert result['usable'] is True
        assert _close(result['palette'][1], [round(c * 0.9) for c in calibration.PURE[1]], tol=15), \
            "the median must track the 3 good photos, not the outlier"

    def test_overexposed_photo_is_blocked(self, cal_home):
        """A clipped (pure-white) card is rejected as overexposed -> not usable."""
        card = calibration.calibration_card()  # white cell reads 1.0 > CLIPPED
        result = calibration.measure([card, card, card])
        assert result['usable'] is False

    def test_underexposed_photo_is_blocked(self, cal_home):
        """A too-dim card (reference white below MIN_WHITE) is rejected -> not usable."""
        dim = Image.fromarray((np.asarray(calibration.calibration_card(), dtype=np.float64) * 0.28).clip(0, 255).astype('uint8'))
        result = calibration.measure([dim, dim, dim])
        assert result['usable'] is False

    def test_real_panel_palette_is_usable(self, cal_home):
        """A real Spectra-6 panel's six colours deviate ~50 CIELAB from the built-in PURE reference
        (that deviation IS what calibration measures). Such a non-PURE card -- framed on a wall and
        photographed, the normal case -- must still read as usable with the right palette, not be
        blocked as 'unexpected'/'too_dark'. Regression for the 2.11.1/2.11.2 real-panel thresholds and
        the palette-agnostic brightness-extreme orientation key (the white cell is the brightest and the
        black cell the darkest solid region on ANY panel -- a rule the CIELAB-vs-PURE fit cannot give for
        a non-PURE palette, and the checkerboard-frequency score cannot survive on a real e-paper photo)."""
        real = [(82, 52, 58), (165, 175, 172), (178, 165, 0),
                (108, 55, 40), (60, 90, 150), (61, 88, 70)]  # a dimmed, warm, chroma-shifted panel
        rng = np.random.RandomState(0)
        card = calibration.calibration_card(real)
        base = np.asarray(card, np.float64) * 0.95 + rng.uniform(0, 3, np.asarray(card).shape)
        photo = Image.fromarray(np.clip(base, 0, 255).astype('uint8'))
        # frame it: a beige wall around the 800x480 card (the usual photographed-on-a-wall setup)
        canvas = Image.new('RGB', (1000, 760), (160, 150, 130))
        ox, oy = (1000 - photo.width) // 2, (760 - photo.height) // 2
        canvas.paste(photo, (ox, oy))
        corners = [np.array([[ox, oy], [ox + photo.width, oy],
                             [ox + photo.width, oy + photo.height], [ox, oy + photo.height]], float)] * 3
        photos = [Image.fromarray((np.asarray(canvas, np.float64) + rng.uniform(0, 3, np.asarray(canvas).shape)).clip(0, 255).astype('uint8'))
                  for _ in range(3)]
        result = calibration.measure(photos, corners)
        assert result['usable'] is True, f"a real (non-PURE) panel must be calibratable: " \
            + str([p['problems'] for p in result['photos']])
        for got, want in zip(result['palette'], real):
            assert _close(got, want, tol=18), f"measured {got} != real panel {want}"

    def test_rotated_nonpure_panel_orientation(self, cal_home):
        """A 90-degree-rotated card of a NON-PURE panel (the real-world case): the CIELAB-vs-PURE fit
        cannot disambiguate the rotation here, but the brightness-extreme key can -- the white cell is
        the brightest and the black cell the darkest solid region in any orientation. Guards the
        2.11.2 orientation key against a palette that is not PURE."""
        real = [(82, 52, 58), (165, 175, 172), (178, 165, 0),
                (108, 55, 40), (60, 90, 150), (61, 88, 70)]
        photo = calibration.calibration_card(real).rotate(90, expand=True)
        canvas = Image.new('RGB', (900, 1100), (160, 150, 130))
        ox, oy = (900 - photo.width) // 2, (1100 - photo.height) // 2
        canvas.paste(photo, (ox, oy))
        corners = np.array([[ox, oy], [ox + photo.width, oy],
                            [ox + photo.width, oy + photo.height], [ox, oy + photo.height]], float)
        lin = calibration._to_linear(np.clip(np.asarray(canvas) / 255.0, 0, 1.0))
        rep = calibration._read_photo(lin, corners)
        assert rep['palette'] is not None, f"rotated non-PURE card must read: {rep['problems']}"
        for got, want in zip(rep['palette'], real):
            assert _close(got, want, tol=18), f"orientation wrong on non-PURE panel: {got} != {want}"


# =============== FR-038 route contract ===============
def _card_jpeg(palette):
    buf = io.BytesIO()
    calibration.calibration_card(palette).save(buf, 'JPEG', quality=95)
    return buf.getvalue()


def _card_jpeg_dimmed(scale=0.9, noise=2.0, seed=0):
    """A JPEG of the PURE card dimmed to ``scale`` (a photographed panel: white reads below 1.0)."""
    img = _panel_sim(calibration.calibration_card(), scale=scale, noise=noise, seed=seed)
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=95)
    return buf.getvalue()


def _multi_photos(named_files):
    """A MultiDict of repeated `photo` fields (this Werkzeug needs a Mapping, not a list)."""
    from werkzeug.datastructures import MultiDict
    return MultiDict([('photo', (io.BytesIO(data), name, 'image/jpeg')) for (name, data) in named_files])


def _nibbles(body: str):
    return [int(d, 16) for d in body if d in '0123456789ABCDEFabcdef']


def _make_rgb(w=400, h=240):
    xs = np.linspace(0, 255, w, dtype=np.uint8)
    ys = np.linspace(0, 255, h, dtype=np.uint8)
    xx, yy = np.meshgrid(xs, ys)
    return __import__('PIL.Image', fromlist=['Image']).fromarray(
        np.stack([xx, yy, (255 - xx).astype(np.uint8)], axis=2), 'RGB')


class TestCalibrationRoutes:
    def test_card_status_then_download_serves_card(self, flask_client, app_module):
        assert app_module.calibration_pending is False
        r = flask_client.post('/calibration/card')
        assert r.status_code == 200 and r.get_json()['ok'] is True
        assert app_module.calibration_pending is True

        r = flask_client.get('/download')  # fires before any photo is touched
        assert r.status_code == 200
        assert r.content_type.startswith('text/plain')
        assert app_module.calibration_pending is False  # consumed

    def test_card_nibbles_stay_in_firmware_code_space(self, flask_client, app_module):
        """Remap guard (FR-038): the card frame uses only {0,1,2,3,5,6}, never 4 (SEC-005)."""
        flask_client.post('/calibration/card')
        body = flask_client.get('/download').get_data(as_text=True)
        nibs = _nibbles(body)
        assert nibs, "empty frame"
        assert 4 not in nibs, "firmware slot 4 is unused"
        assert set(nibs) <= {0, 1, 2, 3, 5, 6}

    def test_download_without_card_request_does_not_serve_card(self, flask_client, app_module):
        # No card was requested -> /download must NOT emit the card (it goes to the normal path).
        assert app_module.calibration_pending is False
        r = flask_client.get('/download')
        # Without a prepared photo this is an error path, but crucially NOT the 200 card.
        assert r.status_code != 200 or 'calibration' not in (r.get_data(as_text=True) or '')

    def test_status_defaults(self, flask_client, app_module):
        data = flask_client.get('/calibration').get_json()
        assert data['enabled'] is False
        assert data['has_measurement'] is False
        assert data['palette'] is None
        assert data['dot_gain'] == calibration.DEFAULT_DOT_GAIN

    def test_apply_then_status_then_reset(self, flask_client, app_module):
        payload = {'palette': [list(c) for c in _REF_PALETTE], 'dot_gain': 0.13,
                  'measured_at': '2026-11-28T12:00:00', 'photos_used': 3}
        r = flask_client.post('/calibration/apply', json=payload)
        assert r.status_code == 200 and r.get_json()['ok'] is True
        data = flask_client.get('/calibration').get_json()
        assert data['has_measurement'] is True
        assert data['palette'] == [list(c) for c in _REF_PALETTE]

        assert flask_client.post('/calibration/reset').get_json()['ok'] is True
        assert flask_client.get('/calibration').get_json()['has_measurement'] is False

    def test_apply_rejects_short_palette(self, flask_client, app_module):
        r = flask_client.post('/calibration/apply', json={'palette': [[1, 2, 3]]})
        assert r.status_code == 400

    def test_measure_round_trip_via_route(self, flask_client, app_module):
        """Posting three dimmed-card JPEGs returns a usable measurement of the displayed colours."""
        b = _card_jpeg_dimmed(scale=0.9)
        r = flask_client.post('/calibration/measure',
                              data=_multi_photos([('c%d.jpg' % i, b) for i in range(3)]))
        assert r.status_code == 200
        data = r.get_json()
        assert data['usable'] is True
        for g, want in zip(data['palette'], [[round(c * 0.9) for c in col] for col in calibration.PURE]):
            assert _close(g, want, tol=20), f"measured {g} != {want}"

    def test_measure_too_few(self, flask_client, app_module):
        b = _card_jpeg_dimmed()
        r = flask_client.post('/calibration/measure',
                              data=_multi_photos([('c0.jpg', b), ('c1.jpg', b)]))
        assert r.status_code == 400

    def test_measure_rejects_non_card(self, flask_client, app_module):
        """A non-card photo makes the batch unusable (200 + usable=false, not an error)."""
        card = _card_jpeg_dimmed()
        solid = np.full((calibration.CARD_H, calibration.CARD_W, 3), (180, 40, 40), dtype=np.uint8)
        bad_buf = io.BytesIO()
        __import__('PIL.Image', fromlist=['Image']).fromarray(solid).save(bad_buf, 'JPEG')
        r = flask_client.post('/calibration/measure',
                              data=_multi_photos([('a.jpg', card), ('b.jpg', card),
                                                  ('c.jpg', bad_buf.getvalue())]))
        assert r.status_code == 200
        assert r.get_json()['usable'] is False

    def test_calibrated_render_uses_measured_palette(self, flask_client, app_module):
        """FR-038 wiring: when calibration is active, the dithered frame comes out of the measured palette."""
        app_module.active_palette = [list(c) for c in _PALETTE_B]
        out = app_module.scale_img_in_memory(_make_rgb())
        colors = _unique_colors(np.array(out))
        assert colors <= _palette_set(_PALETTE_B), "calibrated render must use the measured palette"
        assert not (colors <= _palette_set(_PALETTE_A))


    def test_calibrated_method_builds_table(self, flask_client, app_module, cal_home, monkeypatch):
        """FR-039 wiring: a calibrated dither method with a stored measurement builds the table."""
        def _stub(method, palette, dot_gain, table_params):
            return np.full((3, 3, 3, 3), 128, dtype=np.uint8)
        monkeypatch.setattr('calibration.build_table', _stub)
        cal.save({'on': False, 'palette': [list(c) for c in _PALETTE_B], 'dot_gain': 0.13})
        app_module.dithering_method = 'calibrated_floyd'
        app_module.current_config.setdefault('calibration', {'on': False, 'table_params': dict(calibration.NEUTRAL_TABLE)})
        app_module.current_config['calibration']['on'] = True
        app_module._refresh_calibration_state()
        assert app_module.active_palette is not None
        assert app_module.active_table is not None and app_module.active_table.shape == (3, 3, 3, 3)

    def test_non_calibrated_method_has_no_table(self, flask_client, app_module, cal_home, monkeypatch):
        monkeypatch.setattr('calibration.build_table', lambda *a, **k: np.zeros((3, 3, 3, 3), dtype=np.uint8))
        cal.save({'on': False, 'palette': [list(c) for c in _PALETTE_B], 'dot_gain': 0.13})
        app_module.dithering_method = 'atkinson'
        app_module.current_config.setdefault('calibration', {'on': False, 'table_params': dict(calibration.NEUTRAL_TABLE)})
        app_module.current_config['calibration']['on'] = True
        app_module._refresh_calibration_state()
        assert app_module.active_palette is not None
        assert app_module.active_table is None, "a non-calibrated method must not build a table"

    def test_calibrated_method_without_measurement_degrades(self, flask_client, app_module, cal_home, monkeypatch):
        monkeypatch.setattr('calibration.build_table', lambda *a, **k: np.zeros((3, 3, 3, 3), dtype=np.uint8))
        app_module.dithering_method = 'calibrated_floyd'
        app_module.current_config.setdefault('calibration', {'on': False, 'table_params': dict(calibration.NEUTRAL_TABLE)})
        app_module.current_config['calibration']['on'] = False  # no switch -> no palette -> no table
        app_module._refresh_calibration_state()
        assert app_module.active_palette is None
        assert app_module.active_table is None

    def test_table_cache_is_keyed_by_settings(self, flask_client, app_module, cal_home, monkeypatch):
        """Different table settings produce distinct cache entries (not silently reusing a stale one)."""
        calls = {'n': 0}
        def _stub(method, palette, dot_gain, table_params):
            calls['n'] += 1
            return np.full((3, 3, 3, 3), int(calls['n']), dtype=np.uint8)
        monkeypatch.setattr('calibration.build_table', _stub)
        cal.save({'on': False, 'palette': [list(c) for c in _PALETTE_B], 'dot_gain': 0.13})
        app_module.dithering_method = 'calibrated_floyd'
        app_module.current_config.setdefault('calibration', {'on': False, 'table_params': dict(calibration.NEUTRAL_TABLE)})
        app_module.current_config['calibration']['on'] = True
        app_module.current_config['calibration']['table_params'] = dict(calibration.NEUTRAL_TABLE)
        app_module._refresh_calibration_state()
        first = app_module.active_table.max()
        app_module.current_config['calibration']['table_params'] = dict(calibration.NEUTRAL_TABLE, strength=0.5)
        app_module._refresh_calibration_state()
        assert app_module.active_table.max() != first, "changing a setting must build a fresh table"
        assert len(app_module.table_cache) == 2


class TestFieldAcceptance:
    """FR-040 acceptance (2.11.0): the real field photos - e-paper card in a wooden frame with a
    beige mat, 90 degrees rotated, shot from an angle - must (a) open without error and (b) run
    through the measurement path without the old blind-resize 400. In CI the /shots mount is absent
    so this skips; the full "measurable -> usable" gate is the L4 field test with marked corners.
    A git-ignored ``ui-shots/corners.json`` (per-photo [x,y]x4) enables the automated usable check."""

    def _field_photos(self):
        d = pathlib.Path('/shots')
        if not d.is_dir():
            return []
        return sorted(p for p in d.glob('IMG_904*.jpg') if p.is_file())

    def test_field_photos_open_and_measure(self, cal_home):
        paths = self._field_photos()
        if not paths:
            pytest.skip('field photos not present (CI: no /shots mount)')
        photos = [calibration.open_photo(p) for p in paths]  # must not raise (valid JPEGs)
        assert len(photos) >= 3
        if len(photos) < 3:
            pytest.skip('fewer than 3 field photos present')
        corners = None
        corner_file = pathlib.Path('/shots/corners.json')
        if corner_file.is_file():
            corners = json.loads(corner_file.read_text())
        result = calibration.measure(photos, corners)
        assert 'usable' in result and isinstance(result.get('photos'), list)
        assert len(result['photos']) == len(photos)
        if corners:
            assert result['usable'] is True, 'marked-corner field photos must yield a usable palette'


class TestPhase2:
    """FR-039: the correction table (NumPy port), its build cost, the pre-correction, and the
    dot-gain estimate. Table builds use a small grid for speed except one full grid=17 build that
    exercises the public path (and doubles as the PER-004 cold-build timing analysis)."""

    def test_table_shape_and_range_small(self, cal_home):
        tab = cal._build_table('floyd-steinberg', _PALETTE_B, 0.13, 1.0, 0.0, 0.0, 1.0, grid=7, patch=16, crop=3, iters=4)
        assert tab.shape == (7, 7, 7, 3)
        assert int(tab.min()) >= 0 and int(tab.max()) <= 255

    def test_table_differs_by_ditherer(self, cal_home):
        a = cal._build_table('floyd-steinberg', _PALETTE_B, 0.13, 1.0, 0.0, 0.0, 1.0, grid=7, patch=16, crop=3, iters=4)
        b = cal._build_table('atkinson', _PALETTE_B, 0.13, 1.0, 0.0, 0.0, 1.0, grid=7, patch=16, crop=3, iters=4)
        assert not np.array_equal(a, b), "the two ditherers' correction tables must differ"

    def test_build_table_full_grid_and_neutral(self, cal_home):
        """The public build_table uses the full 17 grid + neutral defaults; valid output, sane cost."""
        import time
        t0 = time.time()
        tab = cal.build_table('floyd-steinberg', _PALETTE_B, 0.13, {})
        elapsed = time.time() - t0
        assert tab.shape == (17, 17, 17, 3)
        assert int(tab.max()) <= 255
        # PER-004 (analysis): the cold build must stay comfortably under the tolerated 15 s.
        assert elapsed < 15.0

    def test_correct_image_noop_at_zero(self, cal_home):
        tab = cal._build_table('floyd-steinberg', _PALETTE_B, 0.13, 1.0, 0.0, 0.0, 1.0, grid=7, patch=16, crop=3, iters=4)
        img = np.full((12, 12, 3), 128, dtype=np.uint8)
        assert bool((cal.correct_image(img, tab, 0.0) == img).all()), "strength 0 must be a no-op"

    def test_correct_image_changes_and_stays_bounded(self, cal_home):
        tab = cal._build_table('floyd-steinberg', _PALETTE_B, 0.13, 1.0, 0.0, 0.0, 1.0, grid=7, patch=16, crop=3, iters=4)
        img = np.random.RandomState(7).randint(0, 256, (12, 12, 3)).astype(np.uint8)
        out = cal.correct_image(img, tab, 1.0)
        assert out.dtype == np.uint8 and out.shape == img.shape
        assert int(out.min()) >= 0 and int(out.max()) <= 255
        assert bool((out != img).any()), "a non-trivial table must change the image"

    def test_dot_gain_estimated_from_checkers(self):
        # a plausible (colour,white) checker reading yields a finite, in-range dot gain
        rel = {'black': 0.0, 'white': 1.0, 'red': 0.3, 'yellow': 0.6, 'blue': 0.4, 'green': 0.2,
                ('black', 'white'): 0.1, ('red', 'white'): 0.35}
        g = cal._dot_gain(rel)
        assert g is not None and 0.03 <= g <= 0.25

    def test_dot_gain_fallback_when_degenerate(self):
        # black and white read identically -> zero checker spread -> cannot estimate -> None
        rel = {'black': 0.5, 'white': 0.5, 'red': 0.5, 'yellow': 0.5, 'blue': 0.5, 'green': 0.5,
                ('black', 'white'): 0.5, ('red', 'white'): 0.5}
        assert cal._dot_gain(rel) is None
