"""
Sprint 4: Asynchronous communication
- Communications are handled asynchronously using threads + select
- A background thread continuously reads from the socket
- The main thread handles STDIN without blocking on network I/O
"""

import select
import socket
import threading


def receive_loop(
    conn_socket: socket.socket,
    stop_event: threading.Event,
    on_message,
    on_disconnect,
):

    buf = b""
    while not stop_event.is_set():
        try:
            ready, _, _ = select.select([conn_socket], [], [], 0.5)
            if not ready:
                continue

            chunk = conn_socket.recv(4096)
            if chunk == b"":

                if not stop_event.is_set():
                    on_disconnect()
                return

            buf += chunk

            # Flushing
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                text = (
                    line.replace(b"\r", b"")
                    .replace(b"\x00", b"")
                    .decode("utf-8", errors="replace")
                )
                if text:
                    on_message(text)

        except OSError:

            if not stop_event.is_set():
                on_disconnect()
            return


def start_receive_thread(
    conn_socket: socket.socket,
    stop_event: threading.Event,
    on_message,
    on_disconnect,
) -> threading.Thread:
    
    t = threading.Thread(
        target=receive_loop,
        args=(conn_socket, stop_event, on_message, on_disconnect),
        daemon=True,
    )
    t.start()
    return t
