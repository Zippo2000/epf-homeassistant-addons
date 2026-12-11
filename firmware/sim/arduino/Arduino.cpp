// Implementation of the Arduino/ESP32 mock core. See Arduino.h.
#include "Arduino.h"

// ------------------------------------------------------------- fake clock
static unsigned long g_millis = 0;
static bool g_serial_verbose = false;

SimPanel sim_panel;
SerialMock Serial;
EspClass ESP; // matches the `extern EspClass ESP;` declaration in Arduino.h
static uint64_t g_last_sleep_us = 0;
static esp_sleep_wakeup_cause_t g_wakeup_cause = ESP_SLEEP_WAKEUP_TIMER;
static uint32_t g_battery_mv = 2000; // -> 4000 mV battery after the x2 divider

unsigned long millis() { return g_millis; }
unsigned long micros() { return g_millis * 1000UL; }
void delay(unsigned long ms) { g_millis += ms; }
void delayMicroseconds(unsigned int us) { g_millis += (us + 999) / 1000; }

// -------------------------------------------------------------------- GPIO
void pinMode(uint8_t pin, uint8_t mode) { (void)pin; (void)mode; }

void digitalWrite(uint8_t pin, uint8_t value)
{
    if (pin < 40) sim_panel.gpio[pin] = value;
}

int digitalRead(uint8_t pin)
{
    // The panel's BUSY line: LOW while the controller is busy. The simulation
    // arms a few busy polls whenever the DISPLAY_REFRESH command (0x12) goes
    // out, which exercises the sketch's EPD_7IN3E_BusyHigh() wait loop
    // without ever hanging it.
    if (pin == SIM_BUSY_PIN)
    {
        if (sim_panel.busy_polls_left > 0)
        {
            sim_panel.busy_polls_left--;
            return LOW;
        }
        return HIGH;
    }
    if (pin < 40) return sim_panel.gpio[pin];
    return HIGH;
}

// -------------------------------------------------------------- battery ADC
void analogReadResolution(int bits) { (void)bits; }
uint32_t analogReadMilliVolts(uint8_t pin) { (void)pin; return g_battery_mv; }
void sim_set_battery_mv(uint32_t mv) { g_battery_mv = mv; }

// ------------------------------------------------------------------- Serial
void SerialMock::begin(unsigned long) {}
void SerialMock::end() {}
void SerialMock::flush() {}

static void serial_out(const std::string &s)
{
    if (g_serial_verbose) fputs(s.c_str(), stdout);
}

void SerialMock::print(const char *s) { serial_out(s ? s : ""); }
void SerialMock::println(const char *s) { serial_out(std::string(s ? s : "") + "\n"); }
void SerialMock::println() { serial_out("\n"); }
void SerialMock::print(const String &s) { serial_out(std::string(s.c_str())); }
void SerialMock::println(const String &s) { serial_out(std::string(s.c_str()) + "\n"); }
void SerialMock::print(int v) { serial_out(std::to_string(v)); }
void SerialMock::println(int v) { serial_out(std::to_string(v) + "\n"); }
void SerialMock::print(unsigned int v) { serial_out(std::to_string(v)); }
void SerialMock::println(unsigned int v) { serial_out(std::to_string(v) + "\n"); }
void SerialMock::print(long v) { serial_out(std::to_string(v)); }
void SerialMock::println(long v) { serial_out(std::to_string(v) + "\n"); }
void SerialMock::print(unsigned long v) { serial_out(std::to_string(v)); }
void SerialMock::println(unsigned long v) { serial_out(std::to_string(v) + "\n"); }
void SerialMock::print(long long v) { serial_out(std::to_string(v)); }
void SerialMock::println(long long v) { serial_out(std::to_string(v) + "\n"); }
void SerialMock::print(unsigned long long v) { serial_out(std::to_string(v)); }
void SerialMock::println(unsigned long long v) { serial_out(std::to_string(v) + "\n"); }
void SerialMock::print(bool v) { serial_out(v ? "1" : "0"); }
void SerialMock::println(bool v) { serial_out(v ? "1" : "0"); }

void SerialMock::printf(const char *fmt, ...)
{
    char buf[512];
    va_list args;
    va_start(args, fmt);
    vsnprintf(buf, sizeof(buf), fmt, args);
    va_end(args);
    serial_out(buf);
}

void sim_serial_verbose(bool on) { g_serial_verbose = on; }

// ------------------------------------------------------------- sleep/restart
void esp_sleep_enable_timer_wakeup(uint64_t time_in_us) { g_last_sleep_us = time_in_us; }
void esp_sleep_enable_ext1_wakeup(uint64_t, int) {}

void esp_deep_sleep_start()
{
    throw DeepSleepException{g_last_sleep_us};
}

esp_sleep_wakeup_cause_t esp_sleep_get_wakeup_cause() { return g_wakeup_cause; }
void sim_set_wakeup_cause(esp_sleep_wakeup_cause_t cause) { g_wakeup_cause = cause; }

void EspClass::restart() { throw EspRestartException{}; }

uint64_t sim_last_sleep_us() { return g_last_sleep_us; }

// --------------------------------------------------------------- sim control
void sim_reset()
{
    g_millis = 0;
    g_last_sleep_us = 0;
    g_wakeup_cause = ESP_SLEEP_WAKEUP_TIMER;
    g_battery_mv = 2000;
    sim_panel.reset();
}
