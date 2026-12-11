#pragma once
// Host-side Preferences (NVS) mock: a flat in-memory map, pre-seedable by
// the harness (e.g. SERVER_BASE_URL, which the captive portal would normally
// have stored on the device).
#include "Arduino.h"

#include <map>
#include <string>

extern std::map<std::string, std::string> sim_nvs;

class Preferences
{
public:
    bool begin(const char *, bool readOnly = false)
    {
        (void)readOnly;
        return true;
    }
    void end() {}

    String getString(const char *key)
    {
        auto it = sim_nvs.find(key ? key : "");
        return String(it != sim_nvs.end() ? it->second.c_str() : "");
    }

    bool putInt(const char *key, int value)
    {
        sim_nvs[key ? key : ""] = std::to_string(value);
        return true;
    }
    bool putString(const char *key, const char *value)
    {
        sim_nvs[key ? key : ""] = value ? value : "";
        return true;
    }

    bool clear()
    {
        sim_nvs.clear();
        return true;
    }
};
