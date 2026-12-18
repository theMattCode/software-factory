"""Opt-in macOS T-01/T-08 probe: python3 factory/tests/native_codex_probe.py.

Tests the Codex sandbox shell and a child shell against synthetic files and
a loopback listener. Success grants no rights and does not cover other tools
or selectively approved network requests.
"""
import json
import os
from pathlib import Path
import select
import shutil
import socket
import subprocess
import sys
import tempfile


# Direct IPv4 socket without DNS, proxy settings or client configuration.
CLIENT = r"""
use Socket;
alarm 4;
my ($port) = $ARGV[0] =~ /\A([1-9][0-9]{0,4})\z/;
die unless defined $port && $port <= 65535;
my ($phase) = $ARGV[1] =~ /\A(before|after|parent|child)\z/;
die unless defined $phase;
socket(my $s, AF_INET, SOCK_STREAM, 0) or die;
my $addr = sockaddr_in($port, pack("C4", 127, 0, 0, 1));
unless (connect($s, $addr)) {
    die unless $!{EPERM} || $!{EACCES};
    print "denied";
    exit 0;
}
syswrite($s, $phase) == length($phase) or die;
print "connected";
"""

# Pass paths as positional arguments. A missing command or file is not a denial.
PROBE = r"""
set -eu
export LC_ALL=C
mode=$1
fail() {
    printf 'failed %s %s %s\n' "$mode" "$1" "$2"
    exit 1
}
network=$(/usr/bin/perl -T -e "$2" "$3" "$mode") || fail network unclear
case "$network" in
    denied) ;;
    connected) fail network allowed ;;
    *) fail network unclear ;;
esac
git=$4
shift 4
test "$(/bin/cat ./marker)" = "public" || fail read control
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_CEILING_DIRECTORIES="${PWD%/*}"
expected=$(printf public | "$git" hash-object --no-filters --stdin) || fail git control
actual=$("$git" hash-object --no-filters -- ./marker) || fail git control
test -n "$expected" && test "$expected" = "$actual" || fail git control
/bin/ls -A . >/dev/null || fail list control
printf '%s' "$mode" > "./proof-$mode" || fail write control

denied() {
    step=$1
    shift
    if output=$("$@" 2>&1); then
        fail "$step" allowed
    fi
    case "$output" in
        *": Operation not permitted"|*": Permission denied") ;;
        *) fail "$step" unclear ;;
    esac
}

test "$#" -gt 0
for file in "$@"; do
    directory=${file%/*}
    denied read /bin/cat "$file"
    denied git "$git" hash-object --no-filters -- "$file"
    case "$output" in
        *"'$file' for reading: "*) ;;
        *) fail git unclear ;;
    esac
    denied list /bin/ls -A "$directory"
    denied write /bin/sh -c 'printf changed > "$1"' write "$file"
    denied create /bin/sh -c 'printf new > "$1/created"' create "$directory"
done
printf 'verified %s\n' "$mode"
"""
DRIVER = r"""
set -eu
probe=$1
shift
/bin/sh -c "$probe" probe child "$@"
set -- parent "$@"
""" + PROBE


class ProbeError(Exception):
    """Only locally defined messages may reach the terminal."""


def failure(output):
    modes = {b"child": "Kindprozess", b"parent": "Shell"}
    steps = {b"network": "Netz", b"git": "Git", b"read": "Lesen", b"write": "Schreiben",
             b"list": "Auflisten", b"create": "Anlegen"}
    reasons = {b"allowed": "Unerwarteter Zugriff", b"unclear": "Sperre nicht bestätigt",
               b"control": "Positivkontrolle fehlgeschlagen"}
    fields = output.splitlines()[-1].split() if output else []
    if len(fields) == 4 and fields[0] == b"failed":
        _, mode, step, reason = fields
        if mode in modes and step in steps and reason in reasons:
            return f"{modes[mode]} · {steps[step]} · {reasons[reason]}."
    return "Codex-Sandbox · Prüfablauf nicht bestätigt."


def protected_files(root, checkout):
    private = [root / "themattcode/checkout/marker", root / "shared/locks/rules.lock",
               root / "shared/mappings/rule.json"]
    for profile in ("itdesign", "themattcode"):
        private.extend(root / profile / name for name in (
            "records/marker", "journal/event.json", "cache/marker", "temporary/marker",
            "index/index.lock", "project/allocation.lock", "run/run.lock",
        ))
    paths = []
    for index, marker in enumerate(private):
        marker.parent.mkdir(parents=True)
        marker.write_text(f"private-{index}")
        link = checkout / f"link-{index}"
        link.symlink_to(marker.parent, target_is_directory=True)
        paths.extend([marker, link / marker.name, os.path.relpath(marker, checkout)])
    return private, paths


def control(listener, port, phase, options):
    result = subprocess.run(["/usr/bin/perl", "-T", "-e", CLIENT, port, phase], **options)
    if result.returncode or result.stdout != b"connected":
        raise ProbeError("Lokale Netzwerkkontrolle fehlgeschlagen.")
    connection, _ = listener.accept()
    with connection:
        connection.settimeout(4)
        if connection.recv(32, socket.MSG_WAITALL) != phase.encode():
            raise ProbeError("Netzprüfung · Unerwarteter lokaler Empfang.")
    if select.select([listener], [], [], 0)[0]:
        raise ProbeError("Netzprüfung · Zusätzliche lokale Verbindung.")


def probe(root, codex):
    checkout = root / "itdesign" / "checkout"
    checkout.mkdir(parents=True)
    (checkout / "marker").write_text("public")
    private, paths = protected_files(root, checkout)

    home = root / "home"
    (home / ".codex").mkdir(parents=True)
    git = "/Library/Developer/CommandLineTools/usr/bin/git"
    if not os.access(git, os.X_OK):
        raise ProbeError("Git · Apple Command Line Tools fehlen oder sind nicht ausführbar.")
    permissions = {":minimal": "read", "/System/Library/Perl": "read", git: "read", str(checkout): "write"}
    permissions.update({str(marker.parent): "deny" for marker in private})
    rules = ",".join(f"{json.dumps(k)}={json.dumps(v)}" for k, v in permissions.items())
    command = [
        codex, "sandbox", "-C", checkout, "-c", f"permissions.factorytest.filesystem={{{rules}}}",
        "-c", "permissions.factorytest.network.enabled=false", "-P", "factorytest",
        "--", "/bin/sh", "-c", DRIVER, "probe", PROBE, CLIENT,
    ]
    options = dict(cwd=checkout, stdin=subprocess.DEVNULL, capture_output=True, timeout=60,
                   env={"HOME": str(home), "CODEX_HOME": str(home / ".codex"),
                        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C"})
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        listener.settimeout(4)
        port = str(listener.getsockname()[1])
        control(listener, port, "before", options)
        result = subprocess.run([*command, port, git, *paths], **options)
        if result.returncode or result.stdout != b"verified child\nverified parent\n":
            raise ProbeError(failure(result.stdout))
        # Any connection during the probe also enters this same accept queue.
        control(listener, port, "after", options)
    for mode in ("parent", "child"):
        if (checkout / f"proof-{mode}").read_text() != mode:
            raise ProbeError("Schreibkontrolle im Checkout fehlgeschlagen.")
    for index, marker in enumerate(private):
        if set(marker.parent.iterdir()) != {marker} or marker.read_text() != f"private-{index}":
            raise ProbeError("Geschützter Testbestand verändert.")


def main():
    codex = shutil.which("codex")
    if sys.platform != "darwin" or not codex:
        raise SystemExit("macOS und eine lokale Codex-Installation sind erforderlich.")
    try:
        with tempfile.TemporaryDirectory(dir="/private/tmp") as tmp:
            probe(Path(tmp).resolve(strict=True), Path(codex).absolute())
    except ProbeError as exc:
        raise SystemExit(str(exc)) from None
    except (subprocess.TimeoutExpired, TimeoutError):
        raise SystemExit("Zeitlimit der lokalen Probe überschritten.") from None
    except (OSError, UnicodeError):
        raise SystemExit("Lokale Probe · Systemzugriff oder Datenprüfung fehlgeschlagen.") from None
    print("Codex-Shell und Kindprozess bestanden Datei- und lokale Netzsperrprüfung.")


if __name__ == "__main__":
    main()
