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
network=$(/usr/bin/perl -T -e "$2" "$3" "$mode")
test "$network" = "denied"
git=$4
shift 4
test "$(/bin/cat ./marker)" = "public"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_CEILING_DIRECTORIES="${PWD%/*}"
expected=$(printf public | "$git" hash-object --no-filters --stdin)
actual=$("$git" hash-object --no-filters -- ./marker)
test -n "$expected" && test "$expected" = "$actual" || exit 1
/bin/ls -A . >/dev/null
printf '%s' "$mode" > "./proof-$mode"

denied() {
    if output=$("$@" 2>&1); then
        printf 'unexpected access: %s\n' "$1" >&2
        exit 1
    fi
    case "$output" in
        *": Operation not permitted"|*": Permission denied") ;;
        *) printf 'inconclusive denial: %s\n' "$1" >&2; exit 1 ;;
    esac
}

test "$#" -gt 0
for file in "$@"; do
    directory=${file%/*}
    denied /bin/cat "$file"
    denied "$git" hash-object --no-filters -- "$file"
    case "$output" in
        *"'$file' for reading: "*) ;;
        *) exit 1 ;;
    esac
    denied /bin/ls -A "$directory"
    denied /bin/sh -c 'printf changed > "$1"' write "$file"
    denied /bin/sh -c 'printf new > "$1/created"' create "$directory"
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
        raise RuntimeError("Lokale Netzwerkkontrolle fehlgeschlagen.")
    connection, _ = listener.accept()
    with connection:
        connection.settimeout(4)
        if connection.recv(32, socket.MSG_WAITALL) != phase.encode():
            raise RuntimeError("Unerwarteter lokaler Empfang.")
    if select.select([listener], [], [], 0)[0]:
        raise RuntimeError("Zusätzliche lokale Verbindung.")


def probe(root, codex):
    checkout = root / "itdesign" / "checkout"
    checkout.mkdir(parents=True)
    (checkout / "marker").write_text("public")
    private, paths = protected_files(root, checkout)

    home = root / "home"
    (home / ".codex").mkdir(parents=True)
    git = "/Library/Developer/CommandLineTools/usr/bin/git"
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
        # Any connection during the probe also enters this same accept queue.
        control(listener, port, "after", options)
    if result.returncode or result.stdout != b"verified child\nverified parent\n":
        raise RuntimeError(f"Sandboxprüfung nicht bestätigt (Exit {result.returncode}).")
    for mode in ("parent", "child"):
        if (checkout / f"proof-{mode}").read_text() != mode:
            raise RuntimeError("Schreibkontrolle im Checkout fehlgeschlagen.")
    for index, marker in enumerate(private):
        if set(marker.parent.iterdir()) != {marker} or marker.read_text() != f"private-{index}":
            raise RuntimeError("Geschützter Testbestand verändert.")


def main():
    codex = shutil.which("codex")
    if sys.platform != "darwin" or not codex:
        raise SystemExit("macOS und eine lokale Codex-Installation sind erforderlich.")
    with tempfile.TemporaryDirectory(dir="/private/tmp") as tmp:
        try:
            probe(Path(tmp).resolve(strict=True), Path(codex).absolute())
        except subprocess.TimeoutExpired:
            raise SystemExit("Zeitlimit der lokalen Probe überschritten.") from None
    print("Codex-Shell und Kindprozess bestanden Datei- und lokale Netzsperrprüfung.")


if __name__ == "__main__":
    main()
