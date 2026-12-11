// ============================================================================
// EPF frame firmware — host-side "digital twin" simulation harness.
//
// Compiles the REAL firmware sources (epd7in3e.ino via include, epd7in3e.cpp,
// epdif.cpp, src/frame_parser.h) against the mock Arduino layer in
// sim/arduino/, and runs them against a REAL local HTTP server that serves
// the add-on's wire format (/download hex stream + /sleep JSON).
//
// What a green run proves (without any hardware):
//   * the sketch's boot flow (battery gate -> init -> WiFi -> update) works,
//   * /download is requested with the batteryCap header,
//   * the hex frame is streamed over a real TCP connection, parsed by the
//     SAME parser code that runs on the device, and every resulting byte
//     reaches the virtual panel in order (SPI capture),
//   * the /sleep response's sleep_duration (ms) is converted to seconds and
//     armed as the deep-sleep wake-up interval (µs),
//   * error paths behave: HTTP 500 -> one retry, HTTP 202 -> wait & retry,
//     low battery -> clear screen + 24 h sleep without ever calling the server.
//
// Run via firmware/run-sim.sh (local g++ or Docker gcc:13).
// ============================================================================

#include "Arduino.h"
#include "SPI.h"
#include "WiFi.h"
#include "HTTPClient.h"
#include "Preferences.h"

#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cstring>
#include <cstdio>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

#include <sys/socket.h>
#include <netinet/in.h>
#include <unistd.h>
#include <arpa/inet.h>

// ---- mock global definitions (declared extern in the mock headers) --------
std::map<std::string, std::string> sim_nvs;
bool sim_wifi_is_saved = true;
bool sim_wifi_autoconnect_result = true;
bool sim_wifi_startportal_result = false;
SPIClass SPI_impl;
WiFiClass WiFi_impl;

// ---- the REAL firmware under test -----------------------------------------
#include "../epd7in3e.ino" // NOLINT — this is the sketch under simulation

// ============================================================================
// Deterministic frame generator + server-format serialization
// ============================================================================

// xorshift32 — deterministic "random" panel content.
static uint32_t g_rng = 0xE9F2026u;
static uint32_t rng_next()
{
    g_rng ^= g_rng << 13;
    g_rng ^= g_rng >> 17;
    g_rng ^= g_rng << 5;
    return g_rng;
}

static const size_t PANEL_BYTES = 800u * 480u / 2u; // 192000

static std::vector<uint8_t> make_frame()
{
    std::vector<uint8_t> frame(PANEL_BYTES);
    for (auto &b : frame) b = (uint8_t)(rng_next() & 0xFF);
    return frame;
}

// Serializes exactly like the add-on's convert_to_hex_format():
// "XX," per byte, a newline after every 16 tokens, trailing delimiters
// stripped (no closing "};").
static std::string hex_stream(const std::vector<uint8_t> &frame)
{
    std::string out;
    out.reserve(frame.size() * 3 + 64);
    char tok[4];
    for (size_t i = 0; i < frame.size(); i++)
    {
        snprintf(tok, sizeof(tok), "%02X,", frame[i]);
        out += tok;
        if ((i + 1) % 16 == 0) out += '\n';
    }
    while (!out.empty() && (out.back() == ',' || out.back() == '\n')) out.pop_back();
    return out;
}

// ============================================================================
// Local HTTP server (stand-in for the add-on; real sockets, real streaming)
// ============================================================================

struct ServerState
{
    std::mutex mtx;
    std::string body;          // the pre-built /download hex stream
    int download_first_status = 200; // scenario knob: status of the 1st /download hit
    long sleep_duration_ms = 300000; // /sleep payload
    std::atomic<int> download_requests{0};
    std::atomic<int> sleep_requests{0};
    std::string last_battery_cap; // header of the latest /download request
};
static ServerState g_srv;
static int g_listen_fd = -1;
static int g_port = 0;

static void send_all(int fd, const char *data, size_t n)
{
    while (n > 0)
    {
        ssize_t k = ::send(fd, data, n, 0);
        if (k <= 0) return;
        data += k;
        n -= (size_t)k;
    }
}

static void handle_conn(int fd)
{
    // Read the request head.
    std::string head;
    char c;
    while (head.size() < 65536)
    {
        ssize_t n = ::recv(fd, &c, 1, 0);
        if (n <= 0) break;
        head += c;
        if (head.size() >= 4 && head.compare(head.size() - 4, 4, "\r\n\r\n") == 0) break;
    }
    if (head.empty()) { ::close(fd); return; }

    // Method + path.
    size_t sp1 = head.find(' ');
    size_t sp2 = head.find(' ', sp1 + 1);
    std::string path = (sp1 != std::string::npos && sp2 != std::string::npos)
                           ? head.substr(sp1 + 1, sp2 - sp1 - 1)
                           : "/";

    // batteryCap header (case-insensitive name match is enough here).
    {
        size_t pos = 0;
        while (pos < head.size())
        {
            size_t eol = head.find("\r\n", pos);
            if (eol == std::string::npos) eol = head.size();
            std::string line = head.substr(pos, eol - pos);
            pos = eol + 2;
            size_t colon = line.find(':');
            if (colon == std::string::npos) continue;
            std::string name = line.substr(0, colon);
            for (auto &ch : name) if (ch >= 'a' && ch <= 'z') ch -= 32;
            if (name == "BATTERYCAP")
            {
                std::lock_guard<std::mutex> lk(g_srv.mtx);
                g_srv.last_battery_cap = line.substr(colon + 1);
                while (!g_srv.last_battery_cap.empty() && g_srv.last_battery_cap[0] == ' ')
                    g_srv.last_battery_cap.erase(g_srv.last_battery_cap.begin());
            }
        }
    }

    if (path == "/download")
    {
        int n = ++g_srv.download_requests;
        int status = (n == 1) ? g_srv.download_first_status : 200;
        if (status == 200)
        {
            std::string hdr = "HTTP/1.0 200 OK\r\nContent-Type: text/plain\r\nContent-Length: " +
                              std::to_string(g_srv.body.size()) + "\r\nConnection: close\r\n\r\n";
            send_all(fd, hdr.data(), hdr.size());
            // Stream in irregular chunks — exercises the sketch's partial-read
            // loop and the parser's chunk-boundary handling for real.
            size_t off = 0;
            while (off < g_srv.body.size())
            {
                size_t chunk = 1 + (rng_next() % 8191);
                if (off + chunk > g_srv.body.size()) chunk = g_srv.body.size() - off;
                send_all(fd, g_srv.body.data() + off, chunk);
                off += chunk;
            }
        }
        else
        {
            std::string hdr = "HTTP/1.0 " + std::to_string(status) + " Error\r\nContent-Length: 0\r\nConnection: close\r\n\r\n";
            send_all(fd, hdr.data(), hdr.size());
        }
    }
    else if (path == "/sleep")
    {
        ++g_srv.sleep_requests;
        std::string payload = "{\"sleep_duration\": " + std::to_string(g_srv.sleep_duration_ms) + "}";
        std::string hdr = "HTTP/1.0 200 OK\r\nContent-Type: application/json\r\nContent-Length: " +
                          std::to_string(payload.size()) + "\r\nConnection: close\r\n\r\n";
        send_all(fd, hdr.data(), hdr.size());
        send_all(fd, payload.data(), payload.size());
    }
    else
    {
        std::string hdr = "HTTP/1.0 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n";
        send_all(fd, hdr.data(), hdr.size());
    }
    ::close(fd);
}

static void server_loop()
{
    for (;;)
    {
        int fd = ::accept(g_listen_fd, nullptr, nullptr);
        if (fd < 0) return;
        handle_conn(fd);
    }
}

static int start_server()
{
    g_listen_fd = (int)::socket(AF_INET, SOCK_STREAM, 0);
    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    addr.sin_port = 0; // ephemeral port
    if (::bind(g_listen_fd, (sockaddr *)&addr, sizeof(addr)) != 0) return -1;
    socklen_t len = sizeof(addr);
    ::getsockname(g_listen_fd, (sockaddr *)&addr, &len);
    g_port = ntohs(addr.sin_port);
    int one = 1;
    ::setsockopt(g_listen_fd, SOL_SOCKET, SO_REUSEADDR, &one, sizeof(one));
    ::listen(g_listen_fd, 4);
    std::thread(server_loop).detach();
    return g_port;
}

// ============================================================================
// Test scaffolding
// ============================================================================

static int g_checks = 0, g_failures = 0;

#define CHECK(cond, ...)                                        \
    do                                                          \
    {                                                           \
        g_checks++;                                             \
        if (!(cond))                                            \
        {                                                       \
            g_failures++;                                       \
            printf("  FAIL [%s:%d]: ", __FILE__, __LINE__);     \
            printf(__VA_ARGS__);                                \
            printf("\n");                                       \
        }                                                       \
    } while (0)

#define CHECK_EQ(a, b, what)                                                        \
    do                                                                              \
    {                                                                               \
        g_checks++;                                                                 \
        auto _va = (a);                                                             \
        auto _vb = (b);                                                             \
        if (!(_va == _vb))                                                          \
        {                                                                           \
            g_failures++;                                                           \
            printf("  FAIL: %s: got %lld, want %lld\n", what,                       \
                   (long long)_va, (long long)_vb);                                 \
        }                                                                           \
    } while (0)

// ---- external-server helpers (E2E mode, EPF_SIM_SERVER_URL) --------------
// Full GET of an http:// URL (plain HTTP, same restriction as the mock
// HTTPClient). Returns the HTTP status, body in *out.
static int http_fetch_all(const std::string &url, std::string &out)
{
    WiFiClient client;
    HTTPClient http;
    http.begin(client, String(url.c_str()));
    int code = http.GET();
    if (code == 200)
    {
        String body = http.getString();
        out.assign(body.c_str());
    }
    http.end();
    return code;
}

// Runs the sketch's setup() and reports how it ended.
struct BootResult
{
    bool deep_slept = false;
    bool restarted = false;
    uint64_t sleep_us = 0;
};

static BootResult run_setup()
{
    BootResult r;
    try
    {
        setup();
    }
    catch (const DeepSleepException &e)
    {
        r.deep_slept = true;
        r.sleep_us = e.sleep_time_us;
    }
    catch (const EspRestartException &)
    {
        r.restarted = true;
    }
    return r;
}

static void scenario_reset(int port, int download_first_status, long sleep_ms)
{
    sim_reset();
    sim_nvs.clear();
    sim_nvs["SERVER_BASE_URL"] = "http://127.0.0.1:" + std::to_string(port);
    sim_wifi_is_saved = true;
    sim_wifi_autoconnect_result = true;
    sim_wifi_startportal_result = false;
    sim_set_battery_mv(2000); // x2 divider -> 4000 mV, above the 3050 mV gate
    {
        std::lock_guard<std::mutex> lk(g_srv.mtx);
        g_srv.download_first_status = download_first_status;
        g_srv.sleep_duration_ms = sleep_ms;
        g_srv.last_battery_cap.clear();
    }
    g_srv.download_requests = 0;
    g_srv.sleep_requests = 0;
}

int main()
{
    const std::vector<uint8_t> frame = make_frame();
    g_srv.body = hex_stream(frame);

    int port = start_server();
    if (port <= 0)
    {
        printf("sim: failed to start local HTTP server\n");
        return 1;
    }
    printf("sim: local server on 127.0.0.1:%d, frame = %zu panel bytes / %zu stream bytes\n",
           port, PANEL_BYTES, g_srv.body.size());

    // ------------------------------------------------------------------
    printf("scenario 1: happy path (200 + full frame + /sleep)\n");
    {
        scenario_reset(port, 200, 300000);
        BootResult r = run_setup();
        CHECK(r.deep_slept, "sketch did not reach deep sleep");
        CHECK_EQ(r.sleep_us, 300ULL * 1000000ULL, "wake-up interval (sleep_duration 300000 ms -> 300 s)");
        CHECK_EQ(g_srv.download_requests.load(), 1, "/download request count");
        CHECK_EQ(g_srv.sleep_requests.load(), 1, "/sleep request count");
        CHECK(g_srv.last_battery_cap.find("4000") != std::string::npos,
              "batteryCap header missing/wrong: '%s'", g_srv.last_battery_cap.c_str());
        CHECK_EQ(sim_panel.panel_ram_data.size(), PANEL_BYTES, "panel RAM bytes received");
        if (sim_panel.panel_ram_data.size() == PANEL_BYTES)
        {
            CHECK(memcmp(sim_panel.panel_ram_data.data(), frame.data(), PANEL_BYTES) == 0,
                  "panel byte stream differs from the served frame");
        }
        // Init precedes the frame, so assert the RAM-write command 0x10 is
        // present in the command sequence (session capture already proves
        // that only bytes between 0x10 and the next command were counted).
        CHECK(std::find(sim_panel.panel_commands.begin(), sim_panel.panel_commands.end(), 0x10) !=
                  sim_panel.panel_commands.end(),
              "panel command sequence lacks 0x10 (RAM write)");
    }

    // ------------------------------------------------------------------
    printf("scenario 2: server 500 once -> sketch retries once and succeeds\n");
    {
        scenario_reset(port, 500, 300000);
        BootResult r = run_setup();
        CHECK(r.deep_slept, "sketch did not reach deep sleep");
        CHECK_EQ(g_srv.download_requests.load(), 2, "/download attempts (first 500, then retry)");
        CHECK_EQ(sim_panel.panel_ram_data.size(), PANEL_BYTES, "panel RAM bytes received");
        CHECK(r.sleep_us == 300ULL * 1000000ULL, "wake-up interval after retry");
    }

    // ------------------------------------------------------------------
    printf("scenario 3: server 202 (processing) once -> sketch waits and retries\n");
    {
        scenario_reset(port, 202, 300000);
        BootResult r = run_setup();
        CHECK(r.deep_slept, "sketch did not reach deep sleep");
        CHECK_EQ(g_srv.download_requests.load(), 2, "/download attempts (first 202, then success)");
        CHECK_EQ(sim_panel.panel_ram_data.size(), PANEL_BYTES, "panel RAM bytes received");
    }

    // ------------------------------------------------------------------
    printf("scenario 4: low battery -> clear screen, 24 h sleep, server untouched\n");
    {
        scenario_reset(port, 200, 300000);
        sim_set_battery_mv(1400); // x2 -> 2800 mV < 3050 mV gate
        BootResult r = run_setup();
        CHECK(r.deep_slept, "sketch did not reach deep sleep");
        CHECK_EQ(r.sleep_us, 86400ULL * 1000000ULL, "low-battery sleep interval (24 h)");
        CHECK_EQ(g_srv.download_requests.load(), 0, "/download must not be called on low battery");
        CHECK_EQ(sim_panel.panel_ram_data.size(), PANEL_BYTES, "Clear() wrote a full frame");
        bool all_white = true;
        for (uint8_t b : sim_panel.panel_ram_data)
            if (b != ((EPD_7IN3E_WHITE << 4) | EPD_7IN3E_WHITE)) { all_white = false; break; }
        CHECK(all_white, "Clear() did not fill the panel with white");
    }

    // ------------------------------------------------------------------
    // Scenario 5 (opt-in): E2E against a REAL add-on server (which talks to a
    // real Immich). Set EPF_SIM_SERVER_URL=http://host:port — e.g.
    // http://host.docker.internal:5000 when the sim runs inside Docker.
    const char *ext_url = getenv("EPF_SIM_SERVER_URL");
    printf("scenario 5: E2E against real add-on server (%s)\n", ext_url ? ext_url : "not set");
    if (ext_url && *ext_url)
    {
        // Expected wake-up interval from the server's /sleep payload. The
        // value is wall-clock based (time until the next wake boundary), and
        // the harness + the sketch fetch it seconds apart -> allow slack.
        std::string sleep_body;
        int sleep_code = http_fetch_all(std::string(ext_url) + "/sleep", sleep_body);
        CHECK_EQ(sleep_code, 200, "E2E: GET /sleep status");
        size_t p = sleep_body.find("sleep_duration");
        long expected_ms = (p == std::string::npos) ? -1 : atol(sleep_body.c_str() + p + 16);
        CHECK(expected_ms > 0, "E2E: /sleep payload has no sleep_duration");

        scenario_reset(port, 200, 300000); // reuse the reset, then repoint
        sim_nvs["SERVER_BASE_URL"] = ext_url;
        BootResult r = run_setup();
        CHECK(r.deep_slept, "E2E: sketch did not reach deep sleep");
        if (expected_ms > 0 && r.deep_slept)
        {
            long long diff = (long long)r.sleep_us - (long long)((expected_ms / 1000) * 1000000L);
            CHECK(diff > -120000000LL && diff < 120000000LL,
                  "E2E: wake-up interval ~= server sleep_duration (+/-120s): got %lld us, server said %lld us",
                  (long long)r.sleep_us, (long long)((expected_ms / 1000) * 1000000L));
        }
        CHECK_EQ(sim_panel.panel_ram_data.size(), PANEL_BYTES,
                 "E2E: panel RAM bytes received from the REAL server frame");

        // Byte-exact cross-check against the frame the server ACTUALLY sent:
        // the recording proxy (e2e-proxy.py) captured it; e2e-check.py decodes
        // it independently (Python, not the sketch's parser) and compares it
        // to this dump. Necessary because IMAGE_ORDER=random means a
        // pre-fetched copy would be a DIFFERENT photo.
        const char *dump = getenv("EPF_SIM_DUMP");
        if (dump && *dump)
        {
            FILE *f = fopen(dump, "wb");
            if (f)
            {
                fwrite(sim_panel.panel_ram_data.data(), 1, sim_panel.panel_ram_data.size(), f);
                fclose(f);
                printf("  panel dumped to %s (%zu bytes)\n", dump, sim_panel.panel_ram_data.size());
            }
            else
            {
                CHECK(false, "E2E: cannot open dump path %s", dump);
            }
        }
    }
    else
    {
        printf("  (skipped — set EPF_SIM_SERVER_URL to run the E2E scenario)\n");
    }

    // ------------------------------------------------------------------
    printf("\nsim: %d checks, %d failures\n", g_checks, g_failures);
    if (g_failures == 0) printf("simulation: ALL SCENARIOS PASSED\n");
    return g_failures == 0 ? 0 : 1;
}
