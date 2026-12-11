#pragma once
// ============================================================================
// Host-side Arduino/ESP32 mock — core API used by the EPF frame firmware.
//
// Part of the firmware "digital twin" (see firmware/README.md): the REAL
// epd7in3e.ino / epd7in3e.cpp / epdif.cpp are compiled on the host against
// these mocks, so the actual sketch control flow runs without hardware.
//
// What is simulated here:
//   * a monotonically advancing FAKE CLOCK (delay() advances it, so the
//     sketch's RETRY_DELAY/10s waits complete instantly),
//   * GPIO state (digitalWrite/digitalRead),
//   * the BUSY pin protocol of the panel (see SimPanel below — the sketch
//     busy-waits in EPD_7IN3E_BusyHigh(), so a naive always-HIGH mock would
//     hide the wait loop and an always-LOW one would hang the simulation),
//   * a simulated battery ADC (analogReadMilliVolts),
//   * the ESP32 sleep/restart API as C++ exceptions the harness catches
//     (DeepSleepException / EspRestartException), recording the requested
//     wake-up interval so tests can assert on it.
//
// NOTE (Windows): this file MUST be named `Arduino.h` with exactly this
// casing. `arduino.h` would be the SAME file on case-insensitive filesystems
// and silently clobber it — firmware/epdif.h therefore includes <Arduino.h>
// (the canonical spelling the ESP32 core also provides).
// ============================================================================

#include <cstdint>
#include <cstddef>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <string>
#include <vector>

// ---------------------------------------------------------------- constants
#define HIGH 1
#define LOW 0
#define INPUT 0x0
#define OUTPUT 0x1
#define INPUT_PULLUP 0x2
#define GPIO_NUM_2 2

// Arduino's F() flash-string macro — identity on the host.
#define F(x) (x)

// Arduino min/max (the sketch uses min() with int args).
template <typename T> T min(T a, T b) { return a < b ? a : b; }
template <typename T> T max(T a, T b) { return a > b ? a : b; }

// PROGMEM accessor used by the (unused-on-frame) Waveshare display helpers.
#define pgm_read_byte(addr) (*(const unsigned char *)(addr))

// ------------------------------------------------------------ sim exceptions
// esp_deep_sleep_start() / ESP.restart() never return on real hardware; on
// the host they unwind to the harness, which asserts on the recorded state.
struct DeepSleepException
{
    uint64_t sleep_time_us; // the timer wake-up interval that was armed
};
struct EspRestartException
{
};

// ------------------------------------------------------------- fake clock
unsigned long millis();
unsigned long micros();
void delay(unsigned long ms);
void delayMicroseconds(unsigned int us);

// ------------------------------------------------------------------ GPIO
// Pin layout constants mirrored from epdif.h / the sketch (kept here so the
// mock can implement the BUSY protocol without including hardware headers).
#define SIM_DC_PIN 13
#define SIM_BUSY_PIN 25
#define SIM_CS_PIN 14
#define SIM_RST_PIN 4
#define SIM_CONFIG_PIN 2

// The virtual panel: tracks GPIO levels, simulates the BUSY handshake and
// captures the SPI byte stream exactly as the Waveshare controller would see
// it (command phase = DC LOW, data phase = DC HIGH).
struct SimPanel
{
    int gpio[40];                        // current level per pin
    int busy_polls_left = 0;             // >0 -> digitalRead(BUSY) returns LOW
    bool in_ram_session = false;         // between SendCommand(0x10) and next command
    std::vector<uint8_t> panel_commands; // command bytes seen (DC LOW transfers)
    std::vector<uint8_t> panel_ram_data; // data bytes of the current 0x10 session

    SimPanel() { reset(); }

    void reset()
    {
        for (int &p : gpio) p = HIGH; // INPUT_PULLUP / idle-high default
        busy_polls_left = 0;
        in_ram_session = false;
        panel_commands.clear();
        panel_ram_data.clear();
    }
};
extern SimPanel sim_panel;

void pinMode(uint8_t pin, uint8_t mode);
void digitalWrite(uint8_t pin, uint8_t value);
int digitalRead(uint8_t pin);

// ------------------------------------------------------------ battery ADC
void analogReadResolution(int bits);
uint32_t analogReadMilliVolts(uint8_t pin);
void sim_set_battery_mv(uint32_t mv); // the raw GPIO34 reading the ADC mock returns

// --------------------------------------------------------------- Serial
class String; // defined below; SerialMock only needs the declaration here
struct SerialMock
{
    void begin(unsigned long baud);
    void end();
    void print(const char *s);
    void println(const char *s);
    void println();
    void print(const String &s);
    void println(const String &s);
    void print(int v);
    void println(int v);
    void print(unsigned int v);
    void println(unsigned int v);
    void print(long v);
    void println(long v);
    void print(unsigned long v);
    void println(unsigned long v);
    void print(long long v);
    void println(long long v);
    void print(unsigned long long v);
    void println(unsigned long long v);
    void print(bool v);
    void println(bool v);
    void printf(const char *fmt, ...);
    void flush();
};
extern SerialMock Serial;
void sim_serial_verbose(bool on); // default: quiet (harness asserts, not logs)

// -------------------------------------------------- Arduino String (subset)
class String
{
    std::string s;

public:
    String() {}
    String(const char *c) : s(c ? c : "") {}
    String(int v) : s(std::to_string(v)) {}
    String(unsigned int v) : s(std::to_string(v)) {}
    String(long v) : s(std::to_string(v)) {}
    String(unsigned long v) : s(std::to_string(v)) {}
    String(long long v) : s(std::to_string(v)) {}
    String(unsigned long long v) : s(std::to_string(v)) {}

    const char *c_str() const { return s.c_str(); }
    unsigned int length() const { return (unsigned int)s.size(); }
    bool startsWith(const char *prefix) const
    {
        size_t n = strlen(prefix);
        return s.size() >= n && memcmp(s.data(), prefix, n) == 0;
    }
    String substring(unsigned int from) const { return String(s.substr(from).c_str()); }
    String substring(unsigned int from, unsigned int count) const
    {
        return String(s.substr(from, count).c_str());
    }
    bool equalsIgnoreCase(const char *other) const
    {
        if (strlen(other) != s.size()) return false;
        for (size_t i = 0; i < s.size(); i++)
        {
            char a = s[i], b = other[i];
            if (a >= 'A' && a <= 'Z') a += 32;
            if (b >= 'A' && b <= 'Z') b += 32;
            if (a != b) return false;
        }
        return true;
    }
    bool operator==(const char *other) const { return s == other; }
    String operator+(const String &o) const { return String((s + o.s).c_str()); }
    String operator+(const char *o) const { return String((s + o).c_str()); }
    bool empty() const { return s.empty(); }
};

// ------------------------------------------------ ESP32 sleep / restart API
typedef enum
{
    ESP_SLEEP_WAKEUP_TIMER = 1,
    ESP_SLEEP_WAKEUP_EXT1 = 4,
} esp_sleep_wakeup_cause_t;
#define ESP_EXT1_WAKEUP_ALL_LOW 0

void esp_sleep_enable_timer_wakeup(uint64_t time_in_us);
void esp_sleep_enable_ext1_wakeup(uint64_t mask, int mode);
void esp_deep_sleep_start(); // throws DeepSleepException
esp_sleep_wakeup_cause_t esp_sleep_get_wakeup_cause();

struct EspClass
{
    void restart(); // throws EspRestartException
};
extern EspClass ESP;

// ------------------------------------------------------------ sim control
// Resets all mock state (clock, GPIO, panel capture, sleep bookkeeping).
void sim_reset();
// The wake-up interval armed by the last esp_deep_sleep_start(), 0 if none.
uint64_t sim_last_sleep_us();
// Wake cause the next setup() should observe.
void sim_set_wakeup_cause(esp_sleep_wakeup_cause_t cause);
