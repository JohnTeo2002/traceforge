import socket


def main() -> None:
    host = "127.0.0.1"
    port = 8080

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_sock:
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind((host, port))
        server_sock.listen()
        print(f"Server listening on {host}:{port}", flush=True)

        client_sock, client_addr = server_sock.accept()
        with client_sock:
            print(f"Accepted connection from {client_addr[0]}:{client_addr[1]}", flush=True)
            data = client_sock.recv(1024)
            print(f"Received: {data.decode()}", flush=True)


if __name__ == "__main__":
    main()
