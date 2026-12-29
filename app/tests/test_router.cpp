#include <iostream>
#include <string>

#include "router.h"

int failures = 0;

// Calls the router and compares the answer with what we expect.
void check(const std::string& path, int status, const std::string& body) {
    Response r = handle_request(path);
    if (r.status == status && r.body == body) {
        std::cout << "PASS: " << path << "\n";
    } else {
        std::cout << "FAIL: " << path << " expected " << status << " " << body
                  << " but got " << r.status << " " << r.body << "\n";
        failures++;
    }
}

int main() {
    check("/health", 200, "{\"status\":\"ok\"}");
    check("/version", 200, "{\"version\":\"1.0.0\"}");
    check("/add?a=2&b=3", 200, "{\"result\":5}");
    check("/add?a=-4&b=1", 200, "{\"result\":-3}");
    check("/add?a=hello", 400, "{\"error\":\"use /add?a=2&b=3\"}");
    check("/unknown", 404, "{\"error\":\"not found\"}");

    std::cout << failures << " test(s) failed\n";
    return failures == 0 ? 0 : 1;  // Anything except 0 tells Jenkins the tests failed.
}
