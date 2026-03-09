"""
talk.py - Main entry point for the Talk peer-to-peer chat application.
CS-4333/6333 Project 1

Wires together all sprint modules:
  sprint1 - Socket setup and help mode
  sprint2 - Messaging, STATUS, HELP, error reporting
  sprint3 - Auto mode, QUIT, disconnection handling
  sprint4 - Asynchronous receive thread
"""

import argparse
import socket
import sys
import threading

import sprint1
import sprint2
import sprint3
import sprint4


# ── UI helpers ────────────────────────────────────────────────────────────────

def _prompt(username: str) -> str:
    return f"[{username}]: "


def _print_remote(username: str, text: str):
    """Print a message received from the remote peer."""
    sys.stdout.write(f"\r[{username}]: {text}\n")
    sys.stdout.flush()


def _print_banner(local_user: str, remote_user: str, remote_addr: tuple):

    print(f"You     : {local_user:<30}")
    print(f"Peer    : {remote_user:<30}")
    print(f"Address : {remote_addr[0]+':'+str(remote_addr[1]):<30}")


class TalkState:
    def __init__(self):
        self.server_socket: socket.socket | None = None
        self.conn_socket: socket.socket | None = None
        self.local_addr: tuple | None = None
        self.remote_addr: tuple | None = None
        self.stop_event = threading.Event()
        self.local_user = "You"
        self.remote_user = "Remote"

    def cleanup(self):
        sprint3.cleanup(self.conn_socket, self.server_socket, self.stop_event)
        self.conn_socket = None
        self.server_socket = None


def _exchange_names(sock: socket.socket, local_user: str) -> str:
    try:
        sock.sendall((local_user + "\n\0").encode())
        raw = b""
        while b"\n" not in raw:
            chunk = sock.recv(256)
            if not chunk:
                break
            raw += chunk
        name = (
            raw.split(b"\n")[0]
            .replace(b"\x00", b"")
            .decode("utf-8", errors="replace")
            .strip()
        )
        return name or "Remote"
    except OSError:
        return "Remote"


def chat_loop(state: TalkState):

    def on_message(text: str):
        sys.stdout.write(f"\r[{state.remote_user}]: {text}\n")
        sys.stdout.write(_prompt(state.local_user))
        sys.stdout.flush()

    def on_disconnect():
        if not state.stop_event.is_set():
            sys.stdout.write("\r[System]: Connection closed by remote host\n")
            sys.stdout.flush()
        state.cleanup()

    recv_thread = sprint4.start_receive_thread(
        state.conn_socket, state.stop_event, on_message, on_disconnect
    )

    try:
        while not state.stop_event.is_set():
            sys.stdout.write(_prompt(state.local_user))
            sys.stdout.flush()

            try:
                line = sys.stdin.readline()
            except KeyboardInterrupt:
                print()
                state.cleanup()
                break

            if not line:  # EOF
                state.cleanup()
                break

            text = line.rstrip("\r\n")

            if text.strip().upper() == sprint2.KEYWORD_QUIT:
                state.stop_event.set()
                state.cleanup()
                print("[System]: Disconnected. Hope you had a nice chat")
                break

            elif text.strip().upper() == sprint2.KEYWORD_STATUS:
                print(sprint2.format_status(state.remote_addr, state.local_addr))

            elif text.strip().upper() == sprint2.KEYWORD_HELP:
                sprint2.print_keywords()

            else:
                if state.conn_socket and not state.stop_event.is_set():
                    ok = sprint2.send_message(state.conn_socket, text)
                    if not ok and not state.stop_event.is_set():
                        print("[System]: Connection lost while sending!")
                        state.cleanup()
                        break

    except Exception:
        state.cleanup()

    recv_thread.join(timeout=1.0)


def run_server(port: int, state: TalkState):
    reuse = (port == sprint1.DEFAULT_PORT)
    state.server_socket = sprint1.make_server_socket(port, reuse)
    if state.server_socket is None:
        sprint2.report_server_error()
        return

    actual_port = state.server_socket.getsockname()[1]
    state.local_addr = ("127.0.0.1", actual_port)
    state.local_user = input("Your name: ").strip() or "You"

    print(f"[System]: Waiting for connection on port {actual_port}")
    try:
        conn, addr = state.server_socket.accept()
    except OSError:
        return

    state.conn_socket = conn
    state.remote_addr = addr
    state.remote_user = _exchange_names(conn, state.local_user)

    _print_banner(state.local_user, state.remote_user, addr)
    chat_loop(state)


def run_client(host: str, port: int, state: TalkState):
    state.local_user = input("Your name: ").strip() or "You"

    sock = sprint1.make_client_socket(host, port)
    if sock is None:
        sprint2.report_client_error()
        return False

    state.conn_socket = sock
    state.local_addr = sock.getsockname()
    state.remote_addr = (host, port)
    state.remote_user = _exchange_names(sock, state.local_user)

    _print_banner(state.local_user, state.remote_user, state.remote_addr)
    chat_loop(state)
    return True


def run_auto(host: str, port: int, state: TalkState):
    state.local_user = input("Your name: ").strip() or "You"

    conn, srv, is_server = sprint3.try_auto_mode(
        host, port,
        sprint1.make_client_socket,
        sprint1.make_server_socket,
        sprint2.report_client_error,
        sprint2.report_server_error,
    )

    if conn is None and srv is None:
        return

    if is_server:
        state.server_socket = srv
        actual_port = srv.getsockname()[1]
        state.local_addr = ("127.0.0.1", actual_port)

        print(f"[System]: Waiting for connection on port {actual_port}")
        try:
            conn, addr = srv.accept()
        except OSError:
            return

        state.conn_socket = conn
        state.remote_addr = addr
        state.remote_user = _exchange_names(conn, state.local_user)
        _print_banner(state.local_user, state.remote_user, addr)
    else:
        state.conn_socket = conn
        state.local_addr = conn.getsockname()
        state.remote_addr = (host, port)
        state.remote_user = _exchange_names(conn, state.local_user)
        _print_banner(state.local_user, state.remote_user, state.remote_addr)

    chat_loop(state)


def parse_args():
    parser = argparse.ArgumentParser(add_help=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("-s", action="store_true")
    mode.add_argument("-c", nargs="?", const=sprint1.DEFAULT_HOST, metavar="hostname|IP")
    mode.add_argument("-a", nargs="?", const=sprint1.DEFAULT_HOST, metavar="hostname|IP")
    mode.add_argument("-h", action="store_true")
    parser.add_argument("-p", type=int, default=sprint1.DEFAULT_PORT, metavar="port")
    return parser, parser.parse_args()


def main():
    parser, args = parse_args()
    state = TalkState()

    try:
        if args.h:
            sprint1.print_help(sys.argv[0])
        elif args.s:
            run_server(args.p, state)
        elif args.c is not None:
            run_client(args.c, args.p, state)
        elif args.a is not None:
            run_auto(args.a, args.p, state)
        else:
            parser.print_usage(sys.stderr)
            sys.exit(1)
    except KeyboardInterrupt:
        state.cleanup()
        print()


if __name__ == "__main__":
    main()