"""Entry point for the bundled editor and launcher checks."""

import os
import socket
import sys


def main():
    if sys.argv[1:] == ["--locate-game"]:
        from game_locator import locate_game

        if game := locate_game():
            print(game)
            return 0
        return 1
    if sys.argv[1:] == ["--check"]:
        import tkinter
        import tomllib

        tkinter.Tcl()
        return 0
    if sys.argv[1:] == ["--ping"]:
        try:
            with socket.socket(socket.AF_UNIX) as connection:
                connection.settimeout(0.4)
                connection.connect(os.environ["FM27_SOCK"])
                connection.sendall(b"PING\n")
                return int(connection.recv(64) != b"OK pong\n")
        except OSError:
            return 1

    from editor import main as run_editor

    run_editor()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
