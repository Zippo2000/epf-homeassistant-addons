#pragma once
// Host-side SPI mock: captures the byte stream exactly as the Waveshare
// controller sees it. Command phase = DC pin LOW, data phase = DC pin HIGH.
//
// The capture is session-based: only data bytes transferred between
// SendCommand(0x10) (RAM write start — what the sketch uses to stream a
// frame) and the next command byte are collected into `panel_ram_data`.
// That mirrors the real controller, whose RAM window only accepts pixels.
//
// Sending DISPLAY_REFRESH (0x12) arms a few BUSY polls so the sketch's
// busy-wait loop is genuinely exercised (and cannot hang: see Arduino.cpp).
//
// NOTE (Windows): name this file `SPI.h` with exactly this casing — a
// lowercase `spi.h` sibling would be the SAME file on case-insensitive
// filesystems; firmware/epdif.cpp therefore includes <SPI.h>.
#include "Arduino.h"

#define MSBFIRST 1
#define SPI_MODE0 0

struct SPISettings
{
    SPISettings(uint32_t clock, uint8_t bitOrder, uint8_t mode)
    {
        (void)clock;
        (void)bitOrder;
        (void)mode;
    }
};

class SPIClass
{
public:
    void begin() {}
    void beginTransaction(SPISettings s) { (void)s; }
    void endTransaction() {}

    uint8_t transfer(uint8_t data)
    {
        // DC LOW = command phase, DC HIGH = data phase (epd7in3e.cpp).
        if (sim_panel.gpio[SIM_DC_PIN] == LOW)
        {
            sim_panel.panel_commands.push_back(data);
            if (data == 0x10)
                sim_panel.in_ram_session = true; // RAM write start
            else
                sim_panel.in_ram_session = false; // any other command ends it
            if (data == 0x12)
                sim_panel.busy_polls_left = 3; // DISPLAY_REFRESH: pretend busy
        }
        else if (sim_panel.in_ram_session)
        {
            sim_panel.panel_ram_data.push_back(data);
        }
        return 0xFF;
    }
};

extern SPIClass SPI_impl;
#define SPI SPI_impl
