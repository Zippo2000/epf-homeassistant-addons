#pragma once
// Mock of driver/rtc_io.h — the RTC GPIO wake-up configuration is recorded
// as no-ops (the deep-sleep exception carries the wake-up interval instead).
#include "Arduino.h"

#define RTC_GPIO_MODE_INPUT_ONLY 0

inline void rtc_gpio_init(int pin) { (void)pin; }
inline void rtc_gpio_set_direction(int pin, int dir) { (void)pin; (void)dir; }
inline void rtc_gpio_pullup_en(int pin) { (void)pin; }
inline void rtc_gpio_pulldown_dis(int pin) { (void)pin; }
