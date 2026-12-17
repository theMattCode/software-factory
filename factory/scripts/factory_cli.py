"""Technischer Einstieg ohne Zugriff auf Projekte oder geschützte Daten."""

import sys


def main() -> int:
    if sys.argv[1:] == ["--version"]:
        sys.stdout.buffer.write(b'{"version":1}\n')
        return 0
    # Bis zur unabhängigen Abnahme der nativen App-Rechte (LF-27 D) keine Daten lesen.
    sys.stderr.buffer.write(b"Lokaler Zugriff nicht freigegeben.\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())
