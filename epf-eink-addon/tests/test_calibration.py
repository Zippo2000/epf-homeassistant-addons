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

import cpy
import calibration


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
        """Measuring a photo of the card returns the six colours the card shows."""
        card = calibration.calibration_card(_REF_PALETTE)
        assert card.size == (calibration.CARD_W, calibration.CARD_H)
        result = calibration.measure([card, card, card])  # 3 identical photos
        assert result['photos_used'] == 3
        for got, want in zip(result['palette'], _REF_PALETTE):
            assert _close(got, want, tol=1), f"measured {got} != {want}"

    def test_too_few_photos(self, cal_home):
        card = calibration.calibration_card(_REF_PALETTE)
        with pytest.raises(calibration.CalibrationError):
            calibration.measure([card, card])  # 2 < MIN_PHOTOS(3)

    def test_too_many_photos(self, cal_home):
        card = calibration.calibration_card(_REF_PALETTE)
        with pytest.raises(calibration.CalibrationError):
            calibration.measure([card] * 9)  # 9 > MAX_PHOTOS(8)

    def test_rejects_non_card_photo(self, cal_home):
        card = calibration.calibration_card(_REF_PALETTE)
        not_a_card = np.full((calibration.CARD_H, calibration.CARD_W, 3), (180, 40, 40), dtype=np.uint8)
        with pytest.raises(calibration.CalibrationError):
            calibration.measure([card, card, not_a_card])

    def test_card_shape(self, cal_home):
        card = calibration.calibration_card(_REF_PALETTE)
        assert card.mode == 'RGB' and card.size == (800, 480)


# =============== FR-038 route contract ===============
def _card_jpeg(palette):
    buf = io.BytesIO()
    calibration.calibration_card(palette).save(buf, 'JPEG', quality=95)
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
        b = _card_jpeg(_REF_PALETTE)
        r = flask_client.post('/calibration/measure',
                              data=_multi_photos([('c%d.jpg' % i, b) for i in range(3)]))
        assert r.status_code == 200
        got = r.get_json()['palette']
        for g, want in zip(got, _REF_PALETTE):
            assert _close(g, want, tol=4), f"measured {g} != {want}"

    def test_measure_too_few(self, flask_client, app_module):
        b = _card_jpeg(_REF_PALETTE)
        r = flask_client.post('/calibration/measure',
                              data=_multi_photos([('c0.jpg', b), ('c1.jpg', b)]))
        assert r.status_code == 400

    def test_measure_rejects_non_card(self, flask_client, app_module):
        card = _card_jpeg(_REF_PALETTE)
        solid = np.full((calibration.CARD_H, calibration.CARD_W, 3), (180, 40, 40), dtype=np.uint8)
        bad_buf = io.BytesIO()
        __import__('PIL.Image', fromlist=['Image']).fromarray(solid).save(bad_buf, 'JPEG')
        r = flask_client.post('/calibration/measure',
                              data=_multi_photos([('a.jpg', card), ('b.jpg', card),
                                                  ('c.jpg', bad_buf.getvalue())]))
        assert r.status_code == 400

    def test_calibrated_render_uses_measured_palette(self, flask_client, app_module):
        """FR-038 wiring: when calibration is active, the dithered frame comes out of the measured palette."""
        app_module.active_palette = [list(c) for c in _PALETTE_B]
        out = app_module.scale_img_in_memory(_make_rgb())
        colors = _unique_colors(np.array(out))
        assert colors <= _palette_set(_PALETTE_B), "calibrated render must use the measured palette"
        assert not (colors <= _palette_set(_PALETTE_A))
