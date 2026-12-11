#pragma once
// Mock of the captive-portal WiFi manager. The real implementation
// (firmware/WifiCaptive.cpp) needs AsyncTCP/ESPAsyncWebServer/DNSServer and
// a real radio — none of which exist on the host. The simulation only needs
// the contract the sketch uses:
//   isSaved() -> autoConnect()  = the normal "credentials stored" boot path
//   startPortal()               = the first-boot configuration path
// Harness hooks let scenarios steer both.
#include "Arduino.h"

#include <functional>

// --- sim hooks (set by the harness before setup()) ---
extern bool sim_wifi_is_saved;
extern bool sim_wifi_autoconnect_result;
extern bool sim_wifi_startportal_result;

class WifiCaptive
{
    std::function<void()> _resetcallback;

public:
    bool startPortal() { return sim_wifi_startportal_result; }
    bool isSaved() { return sim_wifi_is_saved; }
    void resetSettings() { if (_resetcallback) _resetcallback(); }
    void setResetSettingsCallback(std::function<void()> func) { _resetcallback = func; }
    bool autoConnect() { return sim_wifi_autoconnect_result; }
};

inline WifiCaptive WifiCaptivePortal;
