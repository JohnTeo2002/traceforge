#include <arpa/inet.h>
#include <cstdio>
#include <iostream>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>

int main() {
    // TODO 1: Create an IPv4 TCP socket using socket().
    int server_fd = ::socket(AF_INET, SOCK_STREAM, 0);
    if (server_fd < 0) {
        std::perror("socket");
        return 1;
    }

    int opt = 1;
    if (::setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt)) < 0) {
        std::perror("setsockopt");
        ::close(server_fd);
        return 1;
    }

    // TODO 2: Create a sockaddr_in structure.
    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(8080);
    if (::inet_pton(AF_INET, "127.0.0.1", &addr.sin_addr) <= 0) {
        std::perror("inet_pton");
        ::close(server_fd);
        return 1;
    }

    // TODO 3: Bind the socket to the address.
    if (::bind(server_fd, reinterpret_cast<const sockaddr*>(&addr), sizeof(addr)) < 0) {
        std::perror("bind");
        ::close(server_fd);
        return 1;
    }

    // TODO 4: Put the socket into listening mode.
    if (::listen(server_fd, SOMAXCONN) < 0) {
        std::perror("listen");
        ::close(server_fd);
        return 1;
    }

    // TODO 5: Print "Server listening on 127.0.0.1:8080".
    std::cout << "Server listening on 127.0.0.1:8080" << std::endl;

    // TODO 6: Accept one incoming client connection.
    sockaddr_in client_addr{};
    socklen_t client_len = sizeof(client_addr);
    int client_fd = ::accept(server_fd, reinterpret_cast<sockaddr*>(&client_addr), &client_len);
    if (client_fd < 0) {
        std::perror("accept");
        ::close(server_fd);
        return 1;
    }

    // TODO 7: Close both sockets before exiting.
    ::close(client_fd);
    ::close(server_fd);

    return 0;
}
