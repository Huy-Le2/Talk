"""
Sprint 1: Socket setup
- Bind a server socket to localhost and the default port or a specified port
- Have a server socket listen for incoming connections (server mode)
- Connect a client socket to the server socket (client mode)
- Print help instructions (help mode)
"""

import socket
import sys

DEFAULT_HOST = "localhost"
DEFAULT_PORT = 8000


def make_server_socket(port: int, reuse: bool = True) -> socket.socket | None:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if reuse:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind(("", port))
    except OSError:
        s.close()
        return None
    s.listen(1)
    return s


def make_client_socket(host: str, port: int) -> socket.socket | None:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.connect((host, port))
        return s
    except (ConnectionRefusedError, OSError):
        s.close()
        return None


def print_help(prog_name: str):
    print(f"Author: Huy Le")
    print("Talk - An online chat application.")
    print("\nUsage:")
    print(f"\n  {prog_name} -s [-p portnumber]")
    print(f"      Start in server mode. Listens for an incoming connection.")
    print(f"\n  {prog_name} -c [hostname | IPaddress] [-p portnumber]")
    print(f"      Start in client mode. Connects to hostname/IP on portnumber.")
    print(f"\n  {prog_name} -a [hostname | IPaddress] [-p portnumber]")
    print(f"      Start in auto mode. Tries client first; falls back to server.")
    print(f"\n  {prog_name} -h")
    print(f"      Print this help message.")
    print(f"\nDefaults:")
    print(f"  hostname    = {DEFAULT_HOST}")
    print(f"  portnumber  = {DEFAULT_PORT}")
    print("\nIn-session keywords (not transmitted):")
    print("  STATUS  - Show current connection info.")
    print("  HELP    - Show available keywords.")
    print("  QUIT    - Close connection and exit.")
