// A very small HTTP server. It handles one request at a time.
#include <netinet/in.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>

#include <csignal>
#include <cstdio>
#include <iostream>
#include <sstream>
#include <string>

#include "router.h"

int main() {
    const int port = 8080;

    // Stop cleanly on "docker stop", and do not crash if a client disconnects.
    std::signal(SIGTERM, [](int) { _exit(0); });
    std::signal(SIGINT, [](int) { _exit(0); });
    std::signal(SIGPIPE, SIG_IGN);

    // 1. Create a socket.
    int server = socket(AF_INET, SOCK_STREAM, 0);
    if (server < 0) {
        std::perror("socket");
        return 1;
    }
    int yes = 1;
    setsockopt(server, SOL_SOCKET, SO_REUSEADDR, &yes, sizeof(yes));

    // 2. Attach it to the port.
    sockaddr_in address{};
    address.sin_family = AF_INET;
    address.sin_addr.s_addr = INADDR_ANY;
    address.sin_port = htons(port);
    if (bind(server, reinterpret_cast<sockaddr*>(&address), sizeof(address)) < 0) {
        std::perror("bind");
        return 1;
    }

    // 3. Start listening.
    if (listen(server, 16) < 0) {
        std::perror("listen");
        return 1;
    }
    std::cout << "Service listening on port " << port << std::endl;

    // 4. Answer requests forever.
    while (true) {
        int client = accept(server, nullptr, nullptr);
        if (client < 0) continue;

        // Do not wait more than 2 seconds for a silent client.
        timeval timeout{2, 0};
        setsockopt(client, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof(timeout));

        char buffer[4096];
        ssize_t size = read(client, buffer, sizeof(buffer));
        if (size > 0) {
            // The first line looks like: GET /health HTTP/1.1
            std::istringstream request(std::string(buffer, size));
            std::string method, path;
            request >> method >> path;

            Response response = handle_request(path);
            std::cout << method << " " << path << " " << response.status << std::endl;

            const char* reason = response.status == 200   ? "OK"
                                 : response.status == 400 ? "Bad Request"
                                                          : "Not Found";
            std::string reply = "HTTP/1.1 " + std::to_string(response.status) + " " + reason +
                                "\r\nContent-Type: application/json\r\nContent-Length: " +
                                std::to_string(response.body.size()) +
                                "\r\nConnection: close\r\n\r\n" + response.body;
            if (write(client, reply.data(), reply.size()) < 0) {
                std::perror("write");
            }
        }
        close(client);
    }
}
