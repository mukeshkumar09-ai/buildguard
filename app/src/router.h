#pragma once
#include <string>

// What the service sends back for a request.
struct Response {
    int status;
    std::string body;
};

// Decides the answer for a path such as "/health" or "/add?a=2&b=3".
Response handle_request(const std::string& path);
