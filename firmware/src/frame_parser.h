// frame_parser.h — the frame wire-contract state machine, host-testable.
//
// This is the ONE copy of the tokenization logic used by the ESP32 firmware
// (epd7in3e.ino :: processImageData) AND by the host-side contract tests
// (firmware/test/). It has no Arduino dependencies on purpose: it compiles
// with plain g++ so the server team can verify the wire contract without
// hardware or the ESP32 toolchain.
//
// Wire contract (see firmware/README.md and ARCHITECTURE.md):
//   - The server (add-on /download) sends the dithered 800x480 Spectra-6
//     frame as text/plain: two-digit uppercase-hex tokens ("00".."FF"),
//     comma-separated, a newline every 16 tokens, NO closing "};" (the legacy
//     standalone EPF emitted one; this parser would turn "};" into a
//     spurious 0x00 SendData — do not reintroduce it).
//   - Two 4-bit palette indices are packed per byte: high nibble = even
//     column, low nibble = odd column. 800*480 pixels -> 192000 bytes.
//   - Each parsed token is fed to the panel driver as exactly one byte.
//
// Behaviour notes (deliberately preserved from the original .ino code):
//   - Delimiters are ',', '\n', '\r' and '\0'. ANY other character is
//     appended to the current token buffer; the token is converted with
//     strtol(base 16), which stops at the first non-hex character. A token
//     of pure garbage therefore yields 0x00 — this is the historical
//     "};" bug and the reason the server must emit clean hex only.
//   - Empty token buffers at a delimiter are ignored (no spurious bytes).
//   - A non-empty buffer at end-of-stream is flushed (the server's last
//     line has no trailing comma; whether a trailing newline exists does
//     not matter).

#ifndef EPF_FRAME_PARSER_H
#define EPF_FRAME_PARSER_H

#include <cstdint>
#include <cstdlib>
#include <string>

// True if c terminates the current hex token (server wire format).
inline bool isFrameDelimiter(char c)
{
    return c == ',' || c == '\n' || c == '\r' || c == '\0';
}

// Streaming hex-token parser. Feed arbitrary chunk boundaries; every
// complete token invokes `onByte` exactly once, in stream order.
class HexFrameParser
{
public:
    // Feed one chunk of the response body. Calls onByte(uint8_t) per token.
    template <typename Callback>
    void feed(const uint8_t *data, size_t length, Callback onByte)
    {
        for (size_t i = 0; i < length; ++i)
        {
            char c = static_cast<char>(data[i]);
            if (isFrameDelimiter(c))
            {
                flushToken(onByte);
            }
            else
            {
                tokenBuffer += c;
            }
        }
    }

    // Flush a token that is still pending at end of stream (no trailing
    // delimiter). Mirrors the final `if (!hexBuffer.isEmpty())` in the .ino.
    template <typename Callback>
    void flush(Callback onByte)
    {
        flushToken(onByte);
    }

    // True while a partial token has been accumulated (diagnostics only).
    bool pending() const { return !tokenBuffer.empty(); }

private:
    template <typename Callback>
    void flushToken(Callback onByte)
    {
        if (!tokenBuffer.empty())
        {
            uint8_t byteValue = static_cast<uint8_t>(
                strtol(tokenBuffer.c_str(), nullptr, 16));
            onByte(byteValue);
            tokenBuffer.clear();
        }
    }

    std::string tokenBuffer;
};

#endif // EPF_FRAME_PARSER_H