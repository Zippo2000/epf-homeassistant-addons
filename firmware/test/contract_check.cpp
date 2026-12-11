// contract_check.cpp — CLI wrapper around the frame parser for cross-language
// integration tests: reads a /download-style hex stream from stdin (or a file
// given as argv[1]) and writes the parsed panel bytes raw to stdout.
//
// Usage:
//   contract_check < frame.txt > frame.bin
//
// The add-on test suite (epf-eink-addon/tests/test_frame_contract.py) uses
// this to prove that bytes produced by the REAL server serializer parse back
// to the bytes an independent reference computation expects.

#include "../src/frame_parser.h"

#include <cstdio>
#include <fstream>
#include <iostream>
#include <iterator>
#include <vector>

int main(int argc, char **argv)
{
    std::vector<uint8_t> data;
    if (argc > 1)
    {
        std::ifstream f(argv[1], std::ios::binary);
        if (!f)
        {
            std::fprintf(stderr, "cannot open %s\n", argv[1]);
            return 2;
        }
        data.assign(std::istreambuf_iterator<char>(f), std::istreambuf_iterator<char>());
    }
    else
    {
        data.assign(std::istreambuf_iterator<char>(std::cin), std::istreambuf_iterator<char>());
    }

    size_t count = 0;
    HexFrameParser parser;
    parser.feed(data.data(), data.size(), [&](uint8_t b) {
        std::fputc(b, stdout);
        ++count;
    });
    parser.flush([&](uint8_t b) {
        std::fputc(b, stdout);
        ++count;
    });
    std::fprintf(stderr, "contract_check: %zu panel bytes\n", count);
    return 0;
}