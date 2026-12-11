#pragma once
// Mock filesystem: SPIFFS does not exist on the host; the sketch only needs
// fs_init()/fs_deinit() to be callable no-ops.
#include "Arduino.h"

inline bool fs_init(void) { return true; }
inline void fs_deinit(void) {}
