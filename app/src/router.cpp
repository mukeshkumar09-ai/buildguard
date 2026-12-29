#include "router.h"

#include <cstdio>

Response handle_request(const std::string& path) {
    // Jenkins and the health-check script will call this to see if we are alive.
    if (path == "/health") {
        return {200, "{\"status\":\"ok\"}"};
    }

    if (path == "/version") {
        return {200, "{\"version\":\"1.1.0\"}"};
    }

    // Example: /add?a=2&b=3
    if (path.rfind("/add?", 0) == 0) {
        int a = 0;
        int b = 0;
        char extra = 0;
        // Exactly 2 values must be read. A third means there was junk at the end.
        if (std::sscanf(path.c_str(), "/add?a=%9d&b=%9d%c", &a, &b, &extra) == 2) {
            return {200, "{\"result\":" + std::to_string(a + b) + "}"};
        }
        return {400, "{\"error\":\"use /add?a=2&b=3\"}"};
    }

    return {404, "{\"error\":\"not found\"}"};
}
