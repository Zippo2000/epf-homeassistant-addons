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

// Mini JSON parser for FLAT objects with string or integer values — that
// is all the frame firmware's /sleep contract needs. Quote-aware on
// purpose: the real payload carries timestamp STRINGS containing ':'
// ({"current_time":"2026-12-11 19:23:33",...}) and a naive
// find(':')-scan mis-parses exactly that (seen in the 2.13.1 E2E run).
template <int N>
DeserializationError sim_parse_json(const std::string &payload, StaticJsonDocument<N> &doc)
{
    size_t i = 0;
    bool any = false;
    auto skip_ws = [&]() { while (i < payload.size() && (payload[i] == ' ' || payload[i] == '\t' || payload[i] == '\n' || payload[i] == '\r')) i++; };
    skip_ws();
    if (i >= payload.size() || payload[i] != '{') return DeserializationError(true);
    i++;
    for (;;)
    {
        skip_ws();
        if (i < payload.size() && payload[i] == '}') { i++; break; }
        if (i >= payload.size() || payload[i] != '"') return DeserializationError(true);
        size_t k1 = ++i;
        while (i < payload.size() && payload[i] != '"') i++;
        if (i >= payload.size()) return DeserializationError(true);
        std::string key = payload.substr(k1, i - k1);
        i++;
        skip_ws();
        if (i >= payload.size() || payload[i] != ':') return DeserializationError(true);
        i++;
        skip_ws();
        if (i < payload.size() && payload[i] == '"')
        {
            // String value: skip it (the /sleep contract only reads integers).
            i++;
            while (i < payload.size() && payload[i] != '"')
            {
                if (payload[i] == '\\' && i + 1 < payload.size()) i++;
                i++;
            }
            if (i >= payload.size()) return DeserializationError(true);
            i++;
        }
        else
        {
            char *end = nullptr;
            long val = strtol(payload.c_str() + i, &end, 10);
            if (end == payload.c_str() + i) return DeserializationError(true);
            doc.vals_[key] = val;
            any = true;
            i = (size_t)(end - payload.c_str());
        }
        skip_ws();
        if (i < payload.size() && payload[i] == ',') { i++; continue; }
        if (i < payload.size() && payload[i] == '}') { i++; break; }
        return DeserializationError(true);
    }
    return DeserializationError(!any);
}

// The sketch's call shape: free function, template arg deduced.
template <int N>
DeserializationError deserializeJson(StaticJsonDocument<N> &doc, const String &payload)
{
    return sim_parse_json<N>(std::string(payload.c_str()), doc);
}
