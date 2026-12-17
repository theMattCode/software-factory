"""Technischer Einstieg ohne Zugriff auf Projekte oder geschützte Daten."""

import sys


def main() -> int:
    if sys.argv[1:] == ["--version"]:
        sys.stdout.buffer.write(b'{"version":1}\n')
        return 0
    # Bis zur Hostabnahme (LF-27) bereits vor der Datenübergabe sperren.
    sys.stderr.buffer.write(b"Lokaler Vermittler nicht verfuegbar.\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())
