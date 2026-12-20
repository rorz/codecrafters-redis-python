import socketserver
import threading

HOST = "localhost"
PORT = 6379


class ThreadedTCPRequestHandler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        current_thread = threading.current_thread()
        print(f'Current Thread "{current_thread}"')

        while True:
            data = self.request.recv(1024)
            if not data:
                break

            response = b"+PONG\r\n"
            self.request.sendall(response)


class ThreadedTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    server = ThreadedTCPServer(
        (HOST, PORT), RequestHandlerClass=ThreadedTCPRequestHandler
    )

    with server:
        try:
            # address = server.server_address
            # print(f"Connection from: {address}")
            print("Instantiated server!")
            print(server)

            server.serve_forever()

            # server_thread = threading.Thread(target=server.serve_forever)
            # server_thread.daemon = True
            # server_thread.start()
            # server.serve_forever()
            # print(f"Server loop running in thread: {server_thread.name}")
        except KeyboardInterrupt:
            server.shutdown()

            # server.shutdown()

            # connection, address = server.accept()

            # with connection:
            #     print(f"Connection from: {address}")
            #     while True:
            #         data = connection.recv(1024)
            #         if not data:
            #             break
            #         print(f"RECEIVED:\n=====\n{data}\n======\n\n")
            #         connection.sendall(b"+PONG\r\n")


if __name__ == "__main__":
    main()
