#pragma once
// Minimal ArduinoJson mock — just enough for the sketch's single use:
//   StaticJsonDocument<200> doc;
//   DeserializationError error = deserializeJson(doc, payload);
//   if (!error) sleepDuration = doc["sleep_duration"] | 0;
// Integer-valued keys only (the /sleep contract is one integer field).
#include "Arduino.h"

#include <map>
#include <string>

class DeserializationError
{
    bool failed_ = false;

public:
    DeserializationError() {}
    explicit DeserializationError(bool failed) : failed_(failed) {}
    operator bool() const { return failed_; }
};

class JsonVariant
{
    const std::map<std::string, long> *vals_ = nullptr;
    std::string key_;

public:
    JsonVariant(const std::map<std::string, long> *vals, const std::string &key)
        : vals_(vals), key_(key) {}

    template <typename T>
    T operator|(T fallback) const
    {
        auto it = vals_->find(key_);
        if (it == vals_->end()) return fallback;
        return static_cast<T>(it->second);
    }
};

template <int N>
class StaticJsonDocument
{
public:
    std::map<std::string, long> vals_;

    JsonVariant operator[](const char *key)
    {
        return JsonVariant(&vals_, key ? key : "");
    }
};

// Parses "key": <integer> pairs out of the payload (no nesting, no strings —
// that is all the frame firmware's /sleep contract needs).
template <int N>
DeserializationError sim_parse_json(const std::string &payload, StaticJsonDocument<N> &doc)
{
    size_t i = 0;
    bool any = false;
    while (i < payload.size())
    {
        size_t q1 = payload.find('"', i);
        if (q1 == std::string::npos) break;
        size_t q2 = payload.find('"', q1 + 1);
        if (q2 == std::string::npos) break;
        std::string key = payload.substr(q1 + 1, q2 - q1 - 1);
        size_t colon = payload.find(':', q2 + 1);
        if (colon == std::string::npos) break;
        long val = strtol(payload.c_str() + colon + 1, nullptr, 10);
        doc.vals_[key] = val;
        any = true;
        i = colon + 1;
    }
    return DeserializationError(!any);
}

// The sketch's call shape: free function, template arg deduced.
template <int N>
DeserializationError deserializeJson(StaticJsonDocument<N> &doc, const String &payload)
{
    return sim_parse_json<N>(std::string(payload.c_str()), doc);
}
