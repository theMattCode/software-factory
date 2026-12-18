"""Interne, einmalige App-Sitzung der vertrauenswürdigen lokalen Steuerung.

Die Steuerung liefert einen festen Startbefehl und zwei frische private Verzeichnisse.
observe muss für die überwachte PID Prozess, Sitzung, Auftrag, Konfiguration, Werkzeuge
und effektive Rechte einschließlich Netzwerk unabhängig prüfen. Der Rückgabewert ist
ein 32-Byte-Fingerabdruck aller bestätigten Eigenschaften, sonst None. App-Ausgaben
sind kein Nachweis. Das Modul stellt weder native Isolation noch deren Abnahme bereit.

Die Steuerung muss vor dem Start eine unabhängige native Überwachung einrichten.
confirm_end bestätigt nach der Bereinigung das Ende der gesamten gebundenen Sitzung
einschließlich abgetrennter Prozessgruppen. Die PID dient nur der Zuordnung und
genügt dafür allein nicht. Ohne Bestätigung muss die Reservierung gesperrt bleiben.
"""

import os
import signal
import subprocess
from pathlib import Path
from threading import RLock
from typing import Callable

from broker_access import Evidence, Scope, execute, verify_access
from broker_storage import identity, open_directory

_DENIED = "App-Sitzung nicht bestätigt."
_UNCLEAR = "Ende der App-Sitzung nicht bestätigt."


def _directory(path: Path, *, fresh: bool = False) -> str:
    fd = open_directory(path)
    try:
        result = identity(fd)
        if fresh and os.listdir(fd):
            raise PermissionError(_DENIED)
        return result
    finally:
        os.close(fd)


def _app_grant(evidence: Evidence, scope: Scope) -> bool:
    # Vor dem Start nur den Auftrag prüfen. Erst die unabhängige Beobachtung
    # des tatsächlich gestarteten Prozesses kann die Sitzung freigeben.
    return (scope.action != "initialize" and evidence.recipient in ("codex", "claude")
            and evidence.lock_held is True)


def _exited(pid: int) -> bool:
    # Den Prozess bis zum Beenden der Gruppe nicht abholen, damit die PID gebunden bleibt.
    return os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None


def _check_monitor() -> None:
    # Verfügbarkeit und Flags vor dem Start testen, ohne fremde Kinder abzuholen.
    # Der eigene Prozess kann kein Kind seiner selbst sein.
    try:
        _exited(os.getpid())
    except ChildProcessError:
        return
    raise PermissionError(_DENIED)


class AppSession:
    def __init__(self, scope: Scope, evidence: Evidence, command: tuple[str, ...],
                 workdir: Path, home: Path, observe: Callable[[int, Evidence, Scope], bytes | None],
                 *, confirm_end: Callable[[int, Evidence, Scope], bool]):
        self._scope = scope
        self._evidence = evidence
        self._command = command
        self._workdir = workdir
        self._home = home
        self._observe = observe
        self._confirm_end = confirm_end
        self._owner = os.getpid()
        # execute ruft während der Übergabe wieder verify_native auf.
        self._mutex = RLock()
        self._used = False
        self._sent = False
        self._observing = False
        self._cleanup_failed = False
        self._process: subprocess.Popen | None = None
        self._rights: bytes | None = None

    def _directories(self, *, fresh: bool = False) -> tuple[str, str]:
        work = _directory(self._workdir, fresh=fresh)
        home = _directory(self._home, fresh=fresh)
        if work == home:
            raise PermissionError(_DENIED)
        return work, home

    def __enter__(self) -> "AppSession":
        if self._owner != os.getpid():
            raise PermissionError(_DENIED)
        with self._mutex:
            if self._used:
                raise PermissionError(_DENIED)
            self._used = True
            try:
                verify_access(self._scope, self._evidence, _app_grant)
                command = self._command
                if (type(command) is not tuple or not command or not callable(self._observe)
                        or not callable(self._confirm_end)
                        or any(type(arg) is not str or "\0" in arg for arg in command)
                        or not os.path.isabs(command[0])):
                    raise PermissionError(_DENIED)
                self._ids = self._directories(fresh=True)
                _check_monitor()
                self._process = subprocess.Popen(
                    command, cwd=self._workdir, shell=False, close_fds=True, start_new_session=True,
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    env={"HOME": str(self._home), "PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                    bufsize=0, umask=0o077,
                )
                os.set_blocking(self._process.stdin.fileno(), False)
                self._check(self._evidence, self._scope)
                return self
            except BaseException as exc:
                self._stop()
                if self._cleanup_failed:
                    raise PermissionError(_UNCLEAR) from None
                if not isinstance(exc, Exception):
                    raise
                raise PermissionError(_DENIED) from None

    def _check(self, evidence: Evidence, scope: Scope) -> None:
        verify_access(scope, evidence, _app_grant)
        process = self._process
        if (process is None or self._observing or evidence != self._evidence or scope != self._scope
                or _exited(process.pid)):
            raise PermissionError(_DENIED)
        self._observing = True
        try:
            rights = self._observe(process.pid, evidence, scope)
        finally:
            self._observing = False
        if (self._process is not process or self._owner != os.getpid()
                or type(rights) is not bytes or len(rights) != 32
                or (self._rights is not None and rights != self._rights)
                or self._ids != self._directories() or _exited(process.pid)):
            raise PermissionError(_DENIED)
        self._rights = rights

    def verify_native(self, evidence: Evidence, scope: Scope) -> bool:
        """Broker-Callback. Eine gescheiterte Prüfung entzieht die Freigabe endgültig."""
        if self._owner != os.getpid():
            return False
        with self._mutex:
            try:
                self._check(evidence, scope)
                return True
            except Exception:
                self._stop()
                return False

    def send(self, payload: bytes, *, check: Callable[[], bool]) -> None:
        """Nach frischem Journalabgleich einmalig bis PC_PIPE_BUF atomar übergeben."""
        if self._owner != os.getpid():
            raise PermissionError(_DENIED)
        with self._mutex:
            try:
                if type(payload) is not bytes or self._process is None or self._sent or self._observing:
                    raise PermissionError(_DENIED)
                # Vor allen Callbacks reservieren, auch bei erneutem Aufruf aus check.
                self._sent = True
                stream = self._process.stdin
                if len(payload) > os.fpathconf(stream.fileno(), "PC_PIPE_BUF"):
                    raise PermissionError(_DENIED)

                def deliver(_: Scope) -> None:
                    if os.write(stream.fileno(), payload) != len(payload):
                        raise PermissionError(_DENIED)
                    stream.close()

                execute(self._scope, self._evidence, check, deliver, verify_native=self.verify_native)
            except Exception:
                self._stop()
                raise PermissionError(_DENIED) from None

    def _stop(self) -> None:
        process = self._process
        if process is None:
            return
        # Auch eine abgefangene Unterbrechung darf beim späteren Kontextende
        # nicht wie eine erfolgreiche Bereinigung aussehen.
        self._cleanup_failed = True
        self._process = None
        self._rights = None
        try:
            self._terminate(process)
        except Exception:
            terminated = False
        else:
            terminated = True
        try:
            confirmed = self._confirm_end(process.pid, self._evidence, self._scope)
        except Exception:
            return
        if terminated and confirmed is True:
            self._cleanup_failed = False

    @staticmethod
    def _terminate(process: subprocess.Popen) -> None:
        try:
            # Auch nach Ende des Gruppenleiters können noch Kindprozesse leben.
            _exited(process.pid)
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, ChildProcessError):
            pass
        except PermissionError:
            # macOS meldet für eine Gruppe mit nur einem Zombie auch EPERM.
            if not _exited(process.pid):
                raise
        finally:
            try:
                process.stdin.close()
            finally:
                process.wait(timeout=2)

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._owner != os.getpid():
            raise PermissionError(_DENIED)
        with self._mutex:
            self._stop()
            if self._cleanup_failed:
                raise PermissionError(_UNCLEAR) from None
