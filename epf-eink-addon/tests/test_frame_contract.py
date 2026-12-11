# -*- coding: utf-8 -*-
"""
TC-FR-042: Frame wire-contract tests (server side).

The ESP32 firmware (firmware/ in this repo) parses the /download body
token-by-token with HexFrameParser (firmware/src/frame_parser.h). These tests
pin the SERVER side of that contract against an *independent* reference
implementation of the documented format, so a change to either side without
the other turns the suite red:

  - 800x480 frame -> 192 000 panel bytes -> 192 000 two-digit hex tokens
  - two 4-bit palette indices per byte: HIGH nibble = even column,
    LOW nibble = odd column
  - tokens comma-separated, a newline after every 16 tokens
  - uppercase hex, NO closing "};", NO trailing delimiter
  - palette-index remap `indices > 3 -> +1` (panel LUT order) preserved

The device side of the same spec is pinned by firmware/test/test_frame_parser.cpp
(run via firmware/run-tests.sh); both implementations are deliberately
independent so neither can silently define the contract for the other.
"""

import io
import os
import re
import subprocess

import numpy as np
import pytest
from PIL import Image

from conftest import EPD_W, EPD_H, EPD_PALETTE, create_test_image

# The exact wire format the firmware's isFrameDelimiter() accepts.
TOKEN_RE = re.compile(r"^[0-9A-F]{2}$")


# ============================================================
# Independent reference implementation of the wire contract
# (re-implemented on purpose — must NOT call app.py code)
# ============================================================

def reference_panel_bytes(image, palette):
    """Compute the expected 192 000 panel bytes for an RGB image.

    Mirrors the documented contract: nearest-palette index (Euclidean RGB
    distance), panel-LUT remap (index > 3 -> +1), then two indices packed
    per byte with the even column in the high nibble.
    """
    pixels = np.asarray(image.convert("RGB"), dtype=np.int64)
    pal = np.asarray(palette, dtype=np.int64)
    diffs = np.sqrt(np.sum((pixels[:, :, None, :] - pal[None, None, :, :]) ** 2, axis=3))
    indices = np.argmin(diffs, axis=2)
    indices[indices > 3] += 1  # panel LUT order — part of the contract

    height, width = indices.shape
    out = bytearray()
    for y in range(height):
        for x in range(0, width, 2):
            hi = int(indices[y, x])
            lo = int(indices[y, x + 1]) if x + 1 < width else 0
            out.append((hi << 4) | lo)
    return bytes(out)


def reference_hex_stream(panel_bytes):
    """Serialize panel bytes per the contract: 'XX,' tokens, ',\\n' every 16,
    no trailing delimiter (the server rstrips ',\\n' from the end)."""
    chunks = []
    for i, b in enumerate(panel_bytes):
        chunks.append(f"{b:02X},")
        if (i + 1) % 16 == 0:
            chunks.append("\n")
    return "".join(chunks).rstrip(",\n")


# ============================================================
# TC-FR-042
# ============================================================

class TestFR042FrameContract:
    """The /download serialization must match the firmware's parser contract."""

    def test_output_matches_independent_reference(self, app_module):
        """convert_to_hex_format output == independent reference computation."""
        img = create_test_image(EPD_W, EPD_H)
        content = app_module.convert_to_hex_format(img).read().decode("utf-8")

        expected_panel = reference_panel_bytes(img, EPD_PALETTE)
        expected_text = reference_hex_stream(expected_panel)
        assert content == expected_text

    def test_panel_byte_count(self, app_module):
        """800x480 -> exactly 192 000 panel bytes (2 nibbles per byte)."""
        img = create_test_image(EPD_W, EPD_H)
        content = app_module.convert_to_hex_format(img).read().decode("utf-8")

        tokens = [t for t in content.replace("\n", ",").split(",") if t]
        assert len(tokens) == EPD_W * EPD_H // 2 == 192_000
        assert all(TOKEN_RE.match(t) for t in tokens)

    def test_nibble_order_high_is_even_column(self, app_module):
        """High nibble = even column, low nibble = odd column (documented order)."""
        # A horizontal stripe pattern makes the nibble order visible:
        # columns 0,1 pure black (index 0) then 2,3 pure white (index 1), ...
        img = Image.new("RGB", (8, 2), (0, 0, 0))
        for x in range(8):
            color = EPD_PALETTE[(x // 2) % len(EPD_PALETTE)]
            for y in range(2):
                img.putpixel((x, y), color)
        content = app_module.convert_to_hex_format(img).read().decode("utf-8")
        tokens = [t for t in content.replace("\n", ",").split(",") if t]

        # Each byte pairs columns (2j, 2j+1) WITHIN A ROW: hi = col 2j,
        # lo = col 2j+1. Row-major: byte k of the stream = row k//(W/2).
        bytes_per_row = 8 // 2
        for k, token in enumerate(tokens):
            value = int(token, 16)
            hi, lo = (value >> 4) & 0xF, value & 0xF
            j = k % bytes_per_row  # byte position within the row
            expected_hi = (2 * j) // 2 % len(EPD_PALETTE)
            expected_lo = (2 * j + 1) // 2 % len(EPD_PALETTE)
            assert hi == expected_hi, f"byte {k}: high nibble != even column"
            assert lo == expected_lo, f"byte {k}: low nibble != odd column"

    def test_newline_every_16_tokens(self, app_module):
        """A newline terminates every 16th token — the firmware ignores it."""
        img = create_test_image(EPD_W, EPD_H)
        content = app_module.convert_to_hex_format(img).read().decode("utf-8")

        lines = content.split("\n")
        # 192 000 tokens / 16 = 12 000 lines; the trailing ',\n' is stripped,
        # so the LAST line carries the final 16 tokens without any terminator.
        assert len(lines) == 192_000 // 16
        for line in lines[:-1]:
            # each non-final line is 16 tokens followed by ',' (then '\n')
            parts = line.split(",")
            assert len(parts) == 17 and parts[-1] == ""
            assert all(TOKEN_RE.match(p) for p in parts[:-1])
        last = lines[-1].split(",")
        assert len(last) == 16
        assert all(TOKEN_RE.match(p) for p in last)
        assert not content[-1] in ",\n"  # ends on a hex digit

    def test_no_c_array_terminator(self, app_module):
        """No '};' / '}' / ';' anywhere (the legacy EPF bug — see firmware tests)."""
        img = create_test_image(64, 32)
        content = app_module.convert_to_hex_format(img).read().decode("utf-8")

        assert "};" not in content
        assert "}" not in content
        assert ";" not in content
        assert not content.endswith(",")

    def test_odd_width_geometry_pads_high_nibble(self, app_module):
        """An odd trailing column is padded into the high nibble (zero)."""
        img = Image.new("RGB", (5, 2), (255, 255, 255))  # white -> index 1
        content = app_module.convert_to_hex_format(img).read().decode("utf-8")
        tokens = [t for t in content.replace("\n", ",").split(",") if t]

        assert len(tokens) == 6  # ceil(5/2)=3 per row x 2 rows
        assert tokens[-1] == "10"  # hi=1 (last column), lo=0 (padding)

    def test_download_route_body_matches_contract(self, app_module,
                                                  client_with_mocks):
        """The served /download body obeys the same contract end to end."""
        import responses as responses_mod

        @responses_mod.activate
        def _run():
            from conftest import (MOCK_IMMICH_URL, MOCK_API_KEY,
                                  MOCK_ALBUM_NAME, MOCK_ALBUM_ID,
                                  setup_immich_mocks)
            responses_mod.reset()
            setup_immich_mocks(responses_mod, immich_url=MOCK_IMMICH_URL,
                               api_key=MOCK_API_KEY, album_name=MOCK_ALBUM_NAME,
                               album_id=MOCK_ALBUM_ID)
            client_with_mocks.post("/prepare-photo")
            resp = client_with_mocks.get("/download")
            assert resp.status_code == 200
            assert resp.mimetype == "text/plain"
            content = resp.get_data(as_text=True)
            tokens = [t for t in content.replace("\n", ",").split(",") if t]
            assert len(tokens) == 192_000
            assert all(TOKEN_RE.match(t) for t in tokens)
            assert "};" not in content

        _run()

    @pytest.mark.skipif(
        not os.environ.get("EPF_CONTRACT_CHECK"),
        reason="set EPF_CONTRACT_CHECK=/path/to/contract_check to run the "
               "compiled firmware parser cross-check (firmware/run-tests.sh)",
    )
    def test_cross_language_parser_roundtrip(self, app_module):
        """Feed the real server output through the real firmware parser (C++).

        Only runs when EPF_CONTRACT_CHECK points at a compiled
        firmware/test/contract_check binary — proof that bytes produced by
        app.py parse back to exactly the independently computed panel bytes.
        """
        img = create_test_image(EPD_W, EPD_H)
        content = app_module.convert_to_hex_format(img).read().decode("utf-8")
        expected = reference_panel_bytes(img, EPD_PALETTE)

        proc = subprocess.run(
            [os.environ["EPF_CONTRACT_CHECK"]],
            input=content.encode("utf-8"),
            capture_output=True,
        )
        assert proc.returncode == 0, proc.stderr.decode()
        assert proc.stdout == expected