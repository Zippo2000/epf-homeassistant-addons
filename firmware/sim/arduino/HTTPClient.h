#pragma once
// Host-side HTTPClient mock on top of the socket-backed WiFiClient.
//
// GET() performs a real HTTP/1.0 request against the local server (the
// simulation harness), parses the status line + Content-Length, and leaves
// the connection open so the sketch can stream the body through
// getStreamPtr()->readBytes() exactly like on the device.
#include "Arduino.h"
#include "WiFi.h"

#include <vector>
#include <utility>

#define HTTP_CODE_OK 200
#define HTTP_CODE_NOT_FOUND 404
#define HTTP_CODE_INTERNAL_SERVER_ERROR 500
#define HTTP_CODE_ACCEPTED 202
#define HTTP_CODE_BAD_REQUEST 400
#define HTTP_CODE_UNAUTHORIZED 401

class HTTPClient
{
    WiFiClient *client_ = nullptr;
    std::string url_;
    std::vector<std::pair<std::string, std::string>> headers_;
    unsigned long timeout_ms_ = 0;
    int status_code_ = 0;
    long content_length_ = 0;
    bool body_pending_ = false;

    static bool parse_url(const std::string &url, std::string &host, int &port, std::string &path)
    {
        // Only http://host[:port]/path is supported (the simulation never
        // exercises https — the frame server is plain HTTP on the LAN).
        const std::string prefix = "http://";
        if (url.rfind(prefix, 0) != 0) return false;
        size_t rest = prefix.size();
        size_t slash = url.find('/', rest);
        std::string hostport = (slash == std::string::npos) ? url.substr(rest) : url.substr(rest, slash - rest);
        path = (slash == std::string::npos) ? "/" : url.substr(slash);
        size_t colon = hostport.find(':');
        if (colon == std::string::npos)
        {
            host = hostport;
            port = 80;
        }
        else
        {
            host = hostport.substr(0, colon);
            port = atoi(hostport.c_str() + colon + 1);
        }
        return !host.empty();
    }

public:
    void setTimeout(unsigned long ms) { timeout_ms_ = ms; }
    unsigned long getTimeout() const { return timeout_ms_; }

    void addHeader(const char *name, const String &value)
    {
        headers_.emplace_back(name ? name : "", std::string(value.c_str()));
    }
    void addHeader(const char *name, const char *value)
    {
        headers_.emplace_back(name ? name : "", value ? value : "");
    }

    bool begin(WiFiClient &client, const String &url)
    {
        client_ = &client;
        url_ = url.c_str();
        return true; // connection happens in GET(), like a lazy Arduino client
    }

    int GET()
    {
        std::string host, path;
        int port = 0;
        if (!parse_url(url_, host, port, path)) return -1;

        if (!client_->sim_connect(host.c_str(), port)) return -2;
        int fd = client_->sim_fd();
        if (fd < 0) return -2;

        std::string req = "GET " + path + " HTTP/1.0\r\n";
        for (auto &h : headers_) req += h.first + ": " + h.second + "\r\n";
        req += "Connection: close\r\n\r\n";
        if (::send(fd, req.data(), req.size(), 0) < 0) { client_->stop(); return -3; }

        // Read the response head byte-by-byte until \r\n\r\n.
        std::string head;
        char c;
        ssize_t n;
        while ((n = ::recv(fd, &c, 1, 0)) == 1)
        {
            head += c;
            if (head.size() >= 4 && head.compare(head.size() - 4, 4, "\r\n\r\n") == 0) break;
            if (head.size() > 65536) break; // runaway head guard
        }
        if (head.rfind("HTTP/1", 0) != 0) { client_->stop(); return -4; }

        status_code_ = atoi(head.c_str() + 9);
        content_length_ = 0;
        body_pending_ = false;
        // Parse headers (case-insensitive enough for Content-Length).
        size_t line = 0;
        while (line < head.size())
        {
            size_t eol = head.find("\r\n", line);
            if (eol == std::string::npos) break;
            std::string h = head.substr(line, eol - line);
            line = eol + 2;
            size_t colon = h.find(':');
            if (colon == std::string::npos) continue;
            std::string key = h.substr(0, colon);
            std::string val = h.substr(colon + 1);
            while (!val.empty() && val[0] == ' ') val.erase(val.begin());
            for (auto &ch : key) if (ch >= 'a' && ch <= 'z') ch -= 32;
            if (key == "CONTENT-LENGTH") content_length_ = atol(val.c_str());
        }
        // HTTP/1.0 without Content-Length: body runs until close — treat as
        // "unknown" but still readable via the stream.
        if (content_length_ > 0) body_pending_ = true;
        return status_code_;
    }

    int getSize() const { return (int)content_length_; }

    bool connected() const { return client_ && client_->connected(); }

    WiFiClient *getStreamPtr() { return client_; }

    // Reads and returns the whole remaining body (used for the small
    // /sleep JSON response).
    String getString()
    {
        std::string out;
        char buf[512];
        int n;
        while (client_ && client_->connected() && (n = client_->readBytes((uint8_t *)buf, sizeof(buf))) > 0)
            out.append(buf, n);
        return String(out.c_str());
    }

    String errorToString(int code)
    {
        switch (code)
        {
        case -1: return String("url parse error");
        case -2: return String("connection failed");
        case -3: return String("send failed");
        case -4: return String("invalid response");
        case 0: return String("connect timeout");
        default: return String("HTTP error ");
        }
    }

    void end()
    {
        if (client_) client_->stop();
        client_ = nullptr;
    }
};
