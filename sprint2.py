"""
Sprint 2: Core messaging
- Communicate messages from STDIN across a socket to a remote host
- Communicate messages from a remote host to STDOUT
- Print connection status upon command STATUS
- Print available keywords upon command HELP
- Report client and server errors on STDERR
"""

import sys
import socket

KEYWORD_STATUS = "STATUS"
KEYWORD_QUIT = "QUIT"
KEYWORD_HELP = "HELP"

KEYWORDS = [KEYWORD_STATUS, KEYWORD_QUIT, KEYWORD_HELP]


def print_keywords():
    print("Available Keywords:")
    print("STATUS: Show connection info")
    print("HELP: Show this keyword list")
    print("QUIT: Close connection and exit")



def format_status(remote_addr: tuple | None, local_addr: tuple | None) -> str:
    client_str = f"{remote_addr[0]}:{remote_addr[1]}" if remote_addr else "NONE"
    server_str = f"{local_addr[0]}:{local_addr[1]}" if local_addr else "NONE"
    return f"[STATUS] Client: {client_str}; Server: {server_str}"


def send_message(sock: socket.socket, text: str) -> bool:
    try:
        message = (text + "\n\0").encode("utf-8")
        sock.sendall(message)
        return True
    except OSError:
        return False


def report_client_error():
    print("[System]: Client unable to communicate with server", file=sys.stderr)


def report_server_error():
    print("[System]: Server unable to listen on specified port", file=sys.stderr)
