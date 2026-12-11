#!/usr/bin/env python3
"""Final E2E comparison: frame the add-on ACTUALLY sent (recorded by
e2e-proxy.py) vs the bytes the virtual ESP32 put on its virtual panel
(dumped by the firmware simulation).

The decode here is a deliberately independent Python implementation of the
wire contract (two uppercase hex digits per token, ',' / '\\n' delimiters,
high nibble = even column) — NOT the sketch's parser and NOT the add-on's
packer — so a match is a genuine cross-language, cross-implementation proof:

    real Immich photo -> add-on pipeline (dither+pack) -> hex stream
      -> recording proxy -> sketch parser -> SPI capture == decode(here)

Usage: e2e-check.py <recorded-response.bin> <panel-dump.bin>
"""
import sys

PANEL_BYTES = 800 * 480 // 2  # 192000


def decode_hex_stream(body: bytes) -> bytes:
    out = bytearray()
    i = 0
    n = len(body)
    while i < n:
        ch = body[i : i + 1]
        if ch in (b",", b"\n", b"\r", b" ", b"\t"):
            i += 1
            continue
        token = body[i : i + 2]
        if len(token) != 2:
            raise ValueError(f"truncated token at offset {i}")
        try:
            out.append(int(token, 16))
        except ValueError:
            raise ValueError(f"invalid token {token!r} at offset {i}") from None
        i += 2
    return bytes(out)


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: e2e-check.py <recorded-response.bin> <panel-dump.bin>")
        return 2
    raw = open(sys.argv[1], "rb").read()
    sep = raw.find(b"\r\n\r\n")
    if sep < 0:
        print("FAIL: recorded response has no HTTP head/body separator")
        return 1
    status_line = raw[: sep - sep % 1].split(b"\r\n")[0].decode(errors="replace")
    body = raw[sep + 4 :]
    print(f"E2E check: recorded status: {status_line}")
    if b" 200 " not in raw[:sep]:
        print("FAIL: server did not answer 200")
        return 1
    expected = decode_hex_stream(body)
    panel = open(sys.argv[2], "rb").read()
    print(f"E2E check: decoded server frame: {len(expected)} bytes")
    print(f"E2E check: virtual panel received: {len(panel)} bytes")
    if len(expected) != PANEL_BYTES:
        print(f"FAIL: decoded frame is {len(expected)} bytes, expected {PANEL_BYTES}")
        return 1
    if len(panel) != PANEL_BYTES:
        print(f"FAIL: panel got {len(panel)} bytes, expected {PANEL_BYTES}")
        return 1
    if expected != panel:
        first = next(i for i in range(PANEL_BYTES) if expected[i] != panel[i])
        print(f"FAIL: byte mismatch at offset {first}: server {expected[first]:02X} vs panel {panel[first]:02X}")
        return 1
    print("E2E byte-compare: OK — 192000 panel bytes identical to the decoded server frame")
    return 0


if __name__ == "__main__":
    sys.exit(main())
