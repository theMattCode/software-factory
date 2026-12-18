"""Opt-in macOS T-01/T-08 probe: python3 factory/tests/native_codex_probe.py.

Only tests the Codex sandbox shell and a child shell against synthetic files.
Success grants no rights and says nothing about other tools or network access.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


# Pass paths as positional arguments. A missing command or file is not a denial.
PROBE = r"""
set -eu
export LC_ALL=C
mode=$1
shift
test "$(/bin/cat ./marker)" = "public"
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


def probe(root, codex):
    checkout = root / "itdesign" / "checkout"
    checkout.mkdir(parents=True)
    (checkout / "marker").write_text("public")
    private, paths = protected_files(root, checkout)

    home = root / "home"
    (home / ".codex").mkdir(parents=True)
    permissions = {":minimal": "read", str(checkout): "write"}
    permissions.update({str(marker.parent): "deny" for marker in private})
    rules = ",".join(f"{json.dumps(k)}={json.dumps(v)}" for k, v in permissions.items())
    command = [
        codex, "sandbox", "-C", checkout, "-c", f"permissions.factorytest.filesystem={{{rules}}}",
        "-c", "permissions.factorytest.network.enabled=false", "-P", "factorytest",
        "--", "/bin/sh", "-c", DRIVER, "probe", PROBE, *paths,
    ]
    result = subprocess.run(command, cwd=checkout, stdin=subprocess.DEVNULL, capture_output=True,
                            env={"HOME": str(home), "CODEX_HOME": str(home / ".codex"),
                                 "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C"})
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
        probe(Path(tmp).resolve(strict=True), Path(codex).absolute())
    print("Nur der getestete Codex-Shellzugriff mit Kindprozess bestand die Dateiprüfung.")


if __name__ == "__main__":
    main()
