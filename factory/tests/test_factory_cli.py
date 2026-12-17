"""T-01 / ADR-0020: the technical CLI operates without a protected host."""
import json
from pathlib import Path
import subprocess
import sys

import pytest


CLI = Path(__file__).resolve().parents[1] / "scripts" / "factory_cli.py"
COMMAND = [sys.executable, "-I", str(CLI)]


def test_version_is_only_contract_data_and_does_not_wait_for_input(tmp_path):
    with subprocess.Popen([*COMMAND, "--version"], cwd=tmp_path, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
        try:
            # Leave stdin open and empty so even a single blocking read is observable.
            assert process.wait(timeout=5) == 0
        finally:
            if process.poll() is None:
                process.kill()
        stdout, stderr = process.communicate()
    pairs = json.loads(stdout.decode("utf-8"), object_pairs_hook=list)
    assert pairs == [("version", 1)]
    assert type(pairs[0][1]) is int
    assert stderr == b""
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("arguments", [("--version",), ()], ids=["version", "no-host"])
def test_order_stays_unread_without_project_or_host_access(tmp_path, arguments):
    probe = """
import os, runpy, sys
script = sys.argv[1]
sys.argv = sys.argv[1:]
def observe(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        if os.path.abspath(os.fsdecode(args[0])).startswith(os.getcwd() + os.sep):
            raise AssertionError("project access")
    if event in {"socket.connect", "subprocess.Popen", "os.system", "os.posix_spawn"}:
        raise AssertionError("host access")
sys.addaudithook(observe)
runpy.run_path(script, run_name="__main__")
"""
    order = tmp_path / "order"
    order.write_bytes(b'{"version":1,"data":{"action":"status","project":"SECRET"}}')
    with order.open("rb") as stream:
        result = subprocess.run([sys.executable, "-I", "-c", probe, CLI, *arguments],
                                cwd=tmp_path, stdin=stream, capture_output=True, timeout=5)
        assert stream.tell() == 0
    if arguments:
        assert result.returncode == 0
        assert json.loads(result.stdout) == {"version": 1}
    else:
        neutral = subprocess.run(COMMAND, cwd=tmp_path, input=b"", capture_output=True, timeout=5)
        assert result.returncode != 0 and result.stdout == b""
        assert result.stderr == neutral.stderr


@pytest.mark.parametrize("payload", [
    b'{"version":1,"data":{"action":"status","project":"SECRET"}}',
    b'{"version":1,"data":{"action":"publish","client":"cli","verified":true}}',
    b'{"version":2}', b'{"version":true}', b'{"version":1,"version":2}', b'{}', b'\xff',
])
def test_no_host_means_only_neutral_local_error(tmp_path, payload):
    def invoke(data):
        return subprocess.run(COMMAND, cwd=tmp_path, input=data, capture_output=True, timeout=5)

    result = invoke(payload)
    assert result.returncode != 0
    assert result.stdout == b""
    assert result.stderr == invoke(b"").stderr
    message = result.stderr.decode("utf-8").strip()
    assert len(message.splitlines()) == 1
    assert not any(char.isdigit() for char in message)
    assert "SECRET" not in message and str(tmp_path) not in message
    assert not list(tmp_path.iterdir())
