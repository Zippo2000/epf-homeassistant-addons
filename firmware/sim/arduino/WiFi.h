#pragma once
// Host-side WiFi mock with a REAL socket transport.
//
// WiFiClient is a thin POSIX-socket wrapper: the mock HTTP layer
// (HTTPClient.h) drives it against an actual local HTTP server, so the
// simulation exercises a genuine TCP path (connect / request / stream /
// close) — the same network semantics the ESP32 uses, minus the radio.
#include "Arduino.h"

#include <sys/socket.h>
#include <netinet/in.h>
#include <netdb.h>
#include <unistd.h>
#include <cerrno>

// Values mirror the real ESP32 Arduino core.
enum {
    WL_NO_SHIELD = -1,
    WL_IDLE_STATUS = 0,
    WL_NO_SSID_AVAIL = 1,
    WL_SCAN_COMPLETED = 2,
    WL_CONNECTED = 3,
    WL_CONNECT_FAILED = 4,
    WL_CONNECTION_LOST = 5,
    WL_DISCONNECTED = 6,
};
#define WIFI_OFF 0
#define WIFI_STA 1
#define WIFI_AP 2

class WiFiClient
{
    int fd_ = -1;

public:
    // Connect to host:port (used by the mock HTTPClient::begin).
    bool sim_connect(const char *host, int port)
    {
        stop(); // a retry reuses the same client — drop any stale socket first
        struct addrinfo hints{}, *res = nullptr;
        hints.ai_family = AF_INET;
        hints.ai_socktype = SOCK_STREAM;
        char portstr[16];
        snprintf(portstr, sizeof(portstr), "%d", port);
        if (getaddrinfo(host, portstr, &hints, &res) != 0 || !res) return false;
        fd_ = ::socket(res->ai_family, res->ai_socktype, res->ai_protocol);
        bool ok = false;
        if (fd_ >= 0)
        {
            ok = (::connect(fd_, res->ai_addr, res->ai_addrlen) == 0);
            if (!ok) { ::close(fd_); fd_ = -1; }
        }
        freeaddrinfo(res);
        return ok;
    }

    bool sim_open_fd(int fd) { fd_ = fd; return true; }

    // Arduino Stream API subset: read up to `size` bytes, return how many
    // were actually read (0 on EOF/connection closed).
    int readBytes(uint8_t *buf, size_t size)
    {
        if (fd_ < 0 || size == 0) return 0;
        ssize_t n = ::recv(fd_, buf, size, 0);
        if (n < 0) return 0;
        return (int)n;
    }

    int read()
    {
        uint8_t b;
        return readBytes(&b, 1) == 1 ? b : -1;
    }

    bool connected() const { return fd_ >= 0; }
    int sim_fd() const { return fd_; }
    void stop()
    {
        if (fd_ >= 0) { ::close(fd_); fd_ = -1; }
    }
    ~WiFiClient() { stop(); }
};

class WiFiClientSecure : public WiFiClient
{
public:
    void setInsecure() {} // TLS trust is a no-op in the simulation
};

class WiFiClass
{
    bool g_connected_ = true;
    int g_mode_ = WIFI_OFF;
    bool g_disconnected_ = false;

public:
    void mode(int m) { g_mode_ = m; }
    int getMode() const { return g_mode_; }
    int status() const { return (g_mode_ == WIFI_STA || g_mode_ == WIFI_AP) && g_connected_ ? WL_CONNECTED : WL_DISCONNECTED; }
    bool disconnect(bool wifiOff = false, bool wipeAP = false)
    {
        (void)wifiOff; (void)wipeAP;
        g_disconnected_ = true;
        return true;
    }
    bool wasDisconnected() const { return g_disconnected_; }
    void sim_set_connected(bool on) { g_connected_ = on; }
    bool begin(const char *, const char *) { return true; }
};

extern WiFiClass WiFi_impl;
#define WiFi WiFi_impl
