import socket  # noqa: F401

HOSTNAME = "localhost"
PORT = 6379


def main():
    with socket.create_server(
        address=(HOSTNAME, PORT), reuse_port=True
    ) as server_socket:
        connection, address = server_socket.accept()

        with connection:
            print(f"Connection from: {address}")
            while True:
                data = connection.recv(1024)
                if not data:
                    break
                print(f"RECEIVED:\n=====\n{data}\n======\n\n")
                connection.sendall(b"+PONG\r\n")


if __name__ == "__main__":
    main()
