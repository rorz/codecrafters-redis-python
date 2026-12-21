import socketserver
import threading
from collections import defaultdict
from itertools import takewhile
from string import digits
from typing import Any, Callable, Self

HOST = "localhost"
PORT = 6379


CRLF = "\r\n"
RESP_TYPE_SIGNIFIERS = ["$"]


class RESPParserException(Exception):
    pass


cache = {}


def from_resp_partial(input: bytes) -> str:
    print(f"Processing partial with data: '{input}'")
    str_data = input.decode()
    type = str_data[0]

    if not type:
        raise RESPParserException("RESP input appears to be empty...")

    match type:
        case "$":  # Bulk string
            length_digits = [
                int(char)
                for char in takewhile(lambda char: char in digits, str_data[1:])
            ]

            first_delimiter_idx = len(length_digits) + 1

            first_crlf, string_content, last_crlf = (
                str_data[first_delimiter_idx : first_delimiter_idx + 2],
                str_data[first_delimiter_idx + 2 : -2],
                str_data[-2:],
            )

            print("first_crlf", first_crlf)
            print("string_content", string_content)
            print("last_crlf", last_crlf)

            if first_crlf != CRLF:
                raise RESPParserException(
                    f"Expected CRLF after string length, got: '{first_crlf}'"
                )
            if last_crlf != CRLF:
                raise RESPParserException("Expected CRLF at end of string")

            return string_content

        # case "*":  # Array

        case _:
            raise RESPParserException(
                f"Type '{type}' might be valid RESP but it's not handled yet..."
            )


def from_resp_array(input: bytes) -> list[str]:
    str_data = input.decode()
    type = str_data[0]

    if not type:
        raise RESPParserException("RESP input appears to be empty...")

    if type != "*":
        raise RESPParserException(f"RESP of type '{type}' is not an array...")

    length_digits = [
        int(char) for char in takewhile(lambda char: char in digits, str_data[1:])
    ]

    first_delimiter_idx = 1 + len(length_digits)
    print("STR_DATA", str_data, length_digits)
    crlf, rest = (
        str_data[first_delimiter_idx : first_delimiter_idx + 2],
        str_data[first_delimiter_idx + 2 :],
    )

    print("REST", rest)

    if crlf != CRLF:
        raise RESPParserException(f"Expected CRLF after array length, got: '{crlf}'")

    raw_parts: list[bytes] = []
    current_part_chars: list[str] = []
    for idx, char in enumerate(rest):
        if idx != 0 and current_part_chars and char in RESP_TYPE_SIGNIFIERS:
            raw_parts.append("".join(current_part_chars).encode())
            current_part_chars = []

        current_part_chars.append(char)

        if idx == len(rest) - 1:
            raw_parts.append("".join(current_part_chars).encode())

    print(f"Shipping up raw parts: '{raw_parts}'")

    return [from_resp_partial(partial) for partial in raw_parts]


def to_resp_bulk_string(input: str) -> bytes:
    return f"${len(input)}\r\n{input}\r\n".encode()


RESP_NULL_BULK_STRING = b"$-1\r\n"


def to_resp_simple_string(input: str) -> bytes:
    return f"+{input}\r\n".encode()


class ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    cache: dict
    cache_lock: threading.Lock

    def __init__(
        self,
        server_address: socketserver._AfInetAddress | socketserver._AfInet6Address,
        RequestHandlerClass: Callable[
            [Any, tuple[str, int], Self], socketserver.BaseRequestHandler
        ],
        bind_and_activate: bool = True,
    ) -> None:
        self.cache = {}
        self.cache_lock = threading.Lock()
        super().__init__(server_address, RequestHandlerClass, bind_and_activate)

    def setValue(self, key: str, value: str):
        with self.cache_lock:
            self.cache[key] = value

    def getValue(self, key: str) -> str | None:
        with self.cache_lock:
            return self.cache.get(key)


class ThreadedTCPRequestHandler(socketserver.BaseRequestHandler):
    cache: defaultdict
    server: ThreadedTCPServer  # pyright: ignore[reportIncompatibleVariableOverride]

    def __init__(
        self,
        request: socketserver._RequestType,
        client_address: tuple[str, int],
        server: socketserver.BaseServer,
    ) -> None:
        self.cache = defaultdict(str)
        super().__init__(request, client_address, server)

    def process_request(self, input: list[str]) -> bytes:
        command = input[0].upper()

        match command:
            case "ECHO":
                return_value = input[1]
                return to_resp_bulk_string(return_value)
            case "SET":
                key = input[1]
                value = input[2]
                self.server.setValue(key, value)
                return to_resp_simple_string("OK")
            case "GET":
                key = input[1]
                value = self.server.getValue(key)
                if value:
                    return to_resp_bulk_string(value)
                return RESP_NULL_BULK_STRING
            case _:
                return to_resp_simple_string("PONG")

    def handle(self) -> None:
        current_thread = threading.current_thread()
        print(f'Current Thread "{current_thread}"')

        while True:
            data = self.request.recv(1024)
            if not data:
                break
            print(f"DATA IN:: {data}")
            parsed = from_resp_array(data)
            print(f"PARSED?:: {parsed}")

            response = self.process_request(parsed)

            self.request.sendall(response)


def main():
    server = ThreadedTCPServer(
        (HOST, PORT), RequestHandlerClass=ThreadedTCPRequestHandler
    )

    with server:
        try:
            print("Instantiated server!")
            print(server)
            server.serve_forever()
        except KeyboardInterrupt:
            server.shutdown()


if __name__ == "__main__":
    main()
