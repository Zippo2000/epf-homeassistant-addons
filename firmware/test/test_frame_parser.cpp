// test_frame_parser.cpp — host-side contract tests for the ESP32 frame parser.
//
// Compiles the EXACT header the firmware uses (firmware/src/frame_parser.h)
// with plain g++ — no Arduino, no hardware. These tests pin the wire contract
// from the device side:
//
//   server (/download)  ->  HexFrameParser  ->  one uint8_t per panel byte
//
// The reference packing below is an INDEPENDENT re-implementation of the
// server contract (two 4-bit Spectra-6 indices per byte, high nibble = even
// column, comma-separated uppercase hex, newline every 16 tokens, no closing
// "};"), so a passing run proves firmware-parser and server-serializer agree.

#include "../src/frame_parser.h"

#include <cassert>
#include <cstdio>
#include <cstring>
#include <sstream>
#include <string>
#include <vector>

static int g_checks = 0;
#define CHECK(cond)                                                          \
    do                                                                        \
    {                                                                         \
        ++g_checks;                                                           \
        if (!(cond))                                                          \
        {                                                                     \
            std::fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
            std::exit(1);                                                     \
        }                                                                     \
    } while (0)

// Parse a full stream the way the .ino does: feed chunks, then flush.
static std::vector<uint8_t> parseStream(const std::string &stream, size_t chunk = 64)
{
    std::vector<uint8_t> out;
    HexFrameParser parser;
    size_t off = 0;
    while (off < stream.size())
    {
        size_t n = std::min(chunk, stream.size() - off);
        parser.feed(reinterpret_cast<const uint8_t *>(stream.data() + off), n,
                    [&](uint8_t b) { out.push_back(b); });
        off += n;
    }
    parser.flush([&](uint8_t b) { out.push_back(b); });
    return out;
}

// Independent reference serializer (the server-side contract, re-implemented
// here on purpose — NOT shared code with the add-on):
// 'XX,' per token, ',\n' after every 16th token, trailing ',\n' stripped.
static std::string referenceStream(const std::vector<uint8_t> &bytes)
{
    std::ostringstream os;
    for (size_t i = 0; i < bytes.size(); ++i)
    {
        char tok[3];
        std::snprintf(tok, sizeof(tok), "%02X", bytes[i]);
        os << tok << ',';
        if ((i + 1) % 16 == 0)
            os << '\n';
    }
    std::string s = os.str();
    while (!s.empty() && (s.back() == ',' || s.back() == '\n'))
        s.pop_back();
    return s;
}

// --- 1. delimiter semantics -------------------------------------------------
static void testDelimiters()
{
    CHECK(isFrameDelimiter(','));
    CHECK(isFrameDelimiter('\n'));
    CHECK(isFrameDelimiter('\r'));
    CHECK(isFrameDelimiter('\0'));
    CHECK(!isFrameDelimiter('0'));
    CHECK(!isFrameDelimiter('F'));
    CHECK(!isFrameDelimiter(' '));
    CHECK(!isFrameDelimiter(';'));
    CHECK(!isFrameDelimiter('}'));
}

// --- 2. basic token stream --------------------------------------------------
static void testBasicTokens()
{
    std::string stream = "00,0F,A5,FF\n10,9C,\r01";
    std::vector<uint8_t> expect = {0x00, 0x0F, 0xA5, 0xFF, 0x10, 0x9C, 0x01};
    CHECK(parseStream(stream) == expect);
    // same stream, pathological chunk sizes -> identical result
    CHECK(parseStream(stream, 1) == expect);
    CHECK(parseStream(stream, 3) == expect);
    CHECK(parseStream(stream, 1000) == expect);
}

// --- 3. end-of-stream flush -------------------------------------------------
static void testFlushWithoutTrailingDelimiter()
{
    CHECK(parseStream("AB") == std::vector<uint8_t>({0xAB}));
    CHECK(parseStream("AB,CD") == std::vector<uint8_t>({0xAB, 0xCD}));
    // empty stream -> no bytes
    CHECK(parseStream("") .empty());
    CHECK(parseStream("\n\r,\n").empty());
}

// --- 4. consecutive delimiters produce no spurious bytes --------------------
static void testEmptyTokensIgnored()
{
    CHECK(parseStream("0A,,\n0B") == std::vector<uint8_t>({0x0A, 0x0B}));
}

// --- 5. lowercase hex is accepted (strtol semantics) -------------------------
static void testLowercase()
{
    CHECK(parseStream("a5,ff") == std::vector<uint8_t>({0xA5, 0xFF}));
}

// --- 6. the legacy "}; tail": documented 0x00 hazard -------------------------
// The legacy standalone EPF appended "};\n" to its C-array-style output.
// '}' and ';' are NOT delimiters, so they land in the token buffer and
// strtol("};") == 0 -> one spurious 0x00 byte reached the panel. This test
// PINS that behaviour so nobody "fixes" the parser by accident; the remedy is
// (and always was) that the server emits clean hex without "};" — see
// epf-eink-addon app.py convert_to_hex_format().
static void testLegacyClosingBraceBecomesZero()
{
    CHECK(parseStream("0A,0B,};\n") == std::vector<uint8_t>({0x0A, 0x0B, 0x00}));
}

// --- 7. full-frame simulation: 800x480 -> 192000 panel bytes ----------------
// Build a deterministic palette-index field, pack it per the contract,
// serialize per the contract, parse it back, compare byte-for-byte.
static void testFullFrameRoundTrip()
{
    const int W = 800, H = 480;
    std::vector<uint8_t> reference;
    reference.reserve((size_t)W * H / 2);
    for (int y = 0; y < H; ++y)
    {
        for (int x = 0; x < W; x += 2)
        {
            // deterministic pseudo palette index 0..5
            uint8_t hi = static_cast<uint8_t>((x / 2 + y) % 6);
            uint8_t lo = static_cast<uint8_t>((x / 2 + 3 * y + 1) % 6);
            reference.push_back(static_cast<uint8_t>((hi << 4) | lo));
        }
    }
    CHECK(reference.size() == 192000);

    std::string stream = referenceStream(reference);
    // the exact add-on format: no "};" anywhere, newline every 16 tokens,
    // no trailing delimiter (the server rstrips the final ',\n')
    CHECK(stream.find("};") == std::string::npos);
    CHECK(stream.back() != '\n');
    CHECK(stream.back() != ',');
    CHECK(stream.find(",\n,") == std::string::npos); // no empty tokens

    for (size_t chunk : {size_t(1), size_t(7), size_t(512), size_t(65536)})
    {
        std::vector<uint8_t> parsed = parseStream(stream, chunk);
        CHECK(parsed == reference);
    }
}

int main()
{
    testDelimiters();
    testBasicTokens();
    testFlushWithoutTrailingDelimiter();
    testEmptyTokensIgnored();
    testLowercase();
    testLegacyClosingBraceBecomesZero();
    testFullFrameRoundTrip();
    std::printf("frame_parser: all contract tests passed (%d checks)\n", g_checks);
    return 0;
}