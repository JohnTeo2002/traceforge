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
            buffer = bytearray()

            while True:
                data = client_sock.recv(1024)

                if data == b"":
                    print("Client disconnected", flush=True)
                    break

                # TODO 1: Append incoming bytes to buffer.
                buffer.extend(data)

                # TODO 2: While buffer contains a newline:
                #         Extract one complete message.
                #         Remove that message and its newline from buffer.
                #         Decode and print the message.
                while b"\n" in buffer:
                    newline_index = buffer.index(b"\n")
                    message = bytes(buffer[:newline_index])
                    del buffer[: newline_index + 1]
                    print(f"Received: {message.decode()}", flush=True)


if __name__ == "__main__":
    main()
