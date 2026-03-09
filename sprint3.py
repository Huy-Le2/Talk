"""
Sprint 3: Connection lifecycle
- Complete auto mode (try client first, fall back to server)
- Close the connection upon command QUIT
- Free ports and resources cleanly
- Client and server detect when the connection has closed
"""

import socket
import threading


def cleanup(
    conn_socket: socket.socket | None,
    server_socket: socket.socket | None,
    stop_event: threading.Event,
):
    stop_event.set()

    if conn_socket:
        try:
            conn_socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            conn_socket.close()
        except OSError:
            pass

    if server_socket:
        try:
            server_socket.close()
        except OSError:
            pass


def detect_disconnect(data: bytes) -> bool:
    return data == b""


def try_auto_mode(
    host: str,
    port: int,
    make_client_socket,
    make_server_socket,
    report_client_error,
    report_server_error,
) -> tuple[socket.socket | None, socket.socket | None, bool]:
    conn = make_client_socket(host, port)
    if conn is not None:
        return conn, None, False

    report_client_error()

    srv = make_server_socket(port)
    if srv is None:
        report_server_error()
        return None, None, True

    return None, srv, True
