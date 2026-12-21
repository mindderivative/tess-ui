"""One running copy of an app: the second start hands its command line to the first and ends.

```python
app = App(title="Mail", single_instance="org.example.Mail")
app.on_activate(lambda args: show_inbox())       # a second start, with its arguments
app.on_open(lambda items: [open_message(i) for i in items])   # the file paths and URIs among them
app.run()                                        # the second instance returns here at once
```

`App(single_instance=id)` makes `run()` take an exclusive lock on `<runtime dir>/<id>.lock` (`flock`, released by the system when the process ends, however
it ends) and listen on the Unix socket `<runtime dir>/<id>.sock` (mode 0600). The runtime dir is `$XDG_RUNTIME_DIR`, or a per-user 0700 folder under the
temporary folder when that is not set. An instance that finds the lock held connects to the socket, sends `{"cmd": "activate", "args": [...], "cwd": ...}` as
one line of JSON (at most 64 KB), waits up to two seconds for `{"ok": true}` and returns from `run()` without building anything. The first instance reads
the request on a thread of its own and hands it to the event-loop thread with the app's `thread_handle().call_soon`, where `on_activate(args)` and
`on_open(items)` run.

If the lock is held but nobody answers (a first instance that hangs, or one still starting up for longer than the timeout), the second instance logs a
warning and runs as a normal one: a launch is never lost. A socket file left by a crash is replaced: the lock, not the file, says who is running.
A run that is headless (`max_frames`, `TESS_UI_MAX_FRAMES`, `tesserae build --check`) never takes the lock.

`SingleInstance` is the class behind it, with no window or app: a test gives it a `runtime_dir` of its own.
"""

from __future__ import annotations

import errno
import getpass
import json
import os
import re
import select
import socket
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from loguru import logger

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl

__all__ = ["SingleInstance", "check_id", "default_runtime_dir", "open_items", "MAX_REQUEST", "REPLY_TIMEOUT"]

#: The most bytes one request may have (its line, not counting the newline); a longer one is answered `{"ok": false}` and dropped.
MAX_REQUEST = 64 * 1024

#: How long a second instance waits for the first to answer, in seconds. It also bounds how long a connection may take to send its request.
REPLY_TIMEOUT = 2.0

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
_URI = re.compile(r"[A-Za-z][A-Za-z0-9+.-]+://")
_RETRY = 0.05  # seconds between connection attempts while the first instance has the lock but has not bound its socket yet


def check_id(app_id: str) -> str:
    """The id, if it can name a file: letters, digits, `.`, `_` and `-`, at most 128 characters, not starting with a punctuation mark (`org.example.MyApp`).
    Raises `ValueError` otherwise."""
    if not isinstance(app_id, str) or _ID.fullmatch(app_id) is None:
        raise ValueError(f"single_instance must be an id such as 'org.example.MyApp' (letters, digits, '.', '_' and '-'; at most 128 characters), got {app_id!r}")
    return app_id


def default_runtime_dir(environ: Any = None) -> Path:
    """The folder for the lock and the socket: `$XDG_RUNTIME_DIR` when it names a folder, else `tess_ui-<uid>` under the temporary folder, made with mode 0700.
    Raises `OSError` when that folder exists but is not the user's own or is open to others (another user could put a socket there)."""
    environ = os.environ if environ is None else environ
    found = environ.get("XDG_RUNTIME_DIR")
    if found and os.path.isabs(found) and os.path.isdir(found):
        return Path(found)
    uid = os.getuid() if hasattr(os, "getuid") else None
    path = Path(tempfile.gettempdir()) / f"tess_ui-{uid if uid is not None else getpass.getuser()}"
    path.mkdir(mode=0o700, exist_ok=True)
    if uid is not None:
        status = path.lstat()
        if path.is_symlink() or status.st_uid != uid or status.st_mode & 0o077:
            raise OSError(errno.EACCES, f"{path} is not a private folder of this user (owner, mode 0700 needed)")
    return path


def open_items(args: Iterable[str], cwd: str | None = None) -> list[str]:
    """What `on_open` gets from a request's arguments: each argument that is a URI (`scheme://...`) as it is, and each that names an existing path as its
    absolute, normalized path (a relative one is read against `cwd`, the folder the second instance was started in); every other argument is left out."""
    items = []
    for arg in args:
        if _URI.match(arg):
            items.append(arg)
            continue
        path = os.path.abspath(os.path.join(cwd or "", arg))
        if os.path.exists(path):
            items.append(path)
    return items


def _try_lock(fd: int) -> bool:
    """Takes the exclusive lock on the open file `fd` without waiting; false when another open file holds it."""
    try:
        if sys.platform == "win32":
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        if exc.errno in (errno.EAGAIN, errno.EACCES, errno.EWOULDBLOCK, errno.EDEADLK):
            return False
        raise
    return True


def _read_line(sock: socket.socket, limit: int) -> bytes | None:
    """One line from `sock`, without its newline (the end of the stream ends it too); `None` when it is longer than `limit` bytes."""
    buffer = bytearray()
    while True:
        end = buffer.find(b"\n")
        if end >= 0:
            line = bytes(buffer[:end])
            break
        if len(buffer) > limit:
            return None
        chunk = sock.recv(4096)
        if not chunk:
            line = bytes(buffer)
            break
        buffer += chunk
    return line if len(line) <= limit else None


def _reply(ok: bool, error: str = "") -> bytes:
    return (json.dumps({"ok": True}) if ok else json.dumps({"ok": False, "error": error})).encode() + b"\n"


class SingleInstance:
    """The lock and the socket of one app id: `acquire()` the lock, `listen(handler)` when it is yours, or `send(args)` to the instance that has it.

    `runtime_dir` is where the two files live (default: `default_runtime_dir()`). `handler(args, cwd)` runs on a thread of its own for each request, so it must hand
    its work to the thread that owns the views (`App` does, with `call_soon`); it answers the sender `{"ok": true}`, or `{"ok": false}` when it raises.
    `close()` stops the listener, removes the socket file and releases the lock; the lock file itself stays (removing it would let two processes hold "the"
    lock of different files).
    """

    def __init__(self, app_id: str, runtime_dir: str | os.PathLike[str] | None = None) -> None:
        self.app_id = check_id(app_id)
        self._dir = default_runtime_dir() if runtime_dir is None else Path(runtime_dir)
        self._fd: int | None = None
        self._server: socket.socket | None = None
        self._wake: tuple[socket.socket, socket.socket] | None = None
        self._thread: threading.Thread | None = None
        self._handler: Callable[[list[str], str | None], None] | None = None

    @property
    def lock_path(self) -> Path:
        """`<runtime dir>/<id>.lock`."""
        return self._dir / f"{self.app_id}.lock"

    @property
    def socket_path(self) -> Path:
        """`<runtime dir>/<id>.sock`."""
        return self._dir / f"{self.app_id}.sock"

    @property
    def holds_lock(self) -> bool:
        """Whether `acquire()` got the lock and `close()` has not given it back."""
        return self._fd is not None

    # -- the first instance ------------------------------------------------------------------------------------------------------------------------

    def acquire(self) -> bool:
        """Takes the lock without waiting: true when this is the first instance (a lock this object already holds counts), false when another holds it.
        Raises `OSError` when the lock file cannot be made."""
        if self._fd is not None:
            return True
        self._dir.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.lock_path, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            held = _try_lock(fd)
        except BaseException:
            os.close(fd)
            raise
        if not held:
            os.close(fd)
            return False
        self._fd = fd
        return True

    def listen(self, handler: Callable[[list[str], str | None], None]) -> None:
        """Binds the socket (mode 0600) and starts the daemon thread that answers requests with `handler(args, cwd)`. The lock must be held. A socket file
        that nobody listens on is replaced; one somebody answers on raises `OSError` (`EADDRINUSE`)."""
        if self._fd is None:
            raise RuntimeError("listen() needs the lock: acquire() first")
        if self._server is not None:
            raise RuntimeError("listen() was called twice")
        path = self.socket_path
        self._drop_stale(path)
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            server.bind(str(path))
            if sys.platform != "win32":
                os.chmod(path, 0o600)  # before listen(): nobody can connect while the socket is only bound
            server.listen(8)
        except BaseException:
            server.close()
            raise
        self._handler = handler
        self._server = server
        self._wake = socket.socketpair()
        self._thread = threading.Thread(target=self._accept, args=(server, self._wake[0]), name="tess_ui-single-instance", daemon=True)
        self._thread.start()

    def _drop_stale(self, path: Path) -> None:
        if not os.path.lexists(path):
            return
        probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        probe.settimeout(REPLY_TIMEOUT)
        try:
            probe.connect(str(path))
        except (FileNotFoundError, ConnectionRefusedError):
            logger.info("single instance: replacing the stale socket {}", path)
            path.unlink(missing_ok=True)
        else:
            raise OSError(errno.EADDRINUSE, f"something already listens on {path}")
        finally:
            probe.close()

    def _accept(self, server: socket.socket, wake: socket.socket) -> None:
        while True:
            try:
                ready, _, _ = select.select([server, wake], [], [])
                if wake in ready:
                    return
                conn, _ = server.accept()
            except (OSError, ValueError) as exc:
                if server.fileno() < 0:  # closed under us
                    return
                logger.warning("single instance: accepting a connection failed: {!r}", exc)
                time.sleep(_RETRY)
                continue
            threading.Thread(target=self._serve, args=(conn,), name="tess_ui-single-instance-request", daemon=True).start()

    def _serve(self, conn: socket.socket) -> None:
        with conn:
            conn.settimeout(REPLY_TIMEOUT)
            try:
                line = _read_line(conn, MAX_REQUEST)
                if line == b"":  # a probe that connected and said nothing
                    return
                conn.sendall(_reply(False, f"the request is longer than {MAX_REQUEST} bytes") if line is None else self._answer(line))
            except OSError as exc:  # a client that stalled or went away
                logger.debug("single instance: a request was not completed: {!r}", exc)

    def _answer(self, line: bytes) -> bytes:
        try:
            request = json.loads(line)
        except ValueError:
            return _reply(False, "the request is not JSON")
        if not isinstance(request, dict) or request.get("cmd") != "activate":
            return _reply(False, "unknown command")
        args, cwd = request.get("args", []), request.get("cwd")
        if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args) or not (cwd is None or isinstance(cwd, str)):
            return _reply(False, "args must be a list of strings and cwd a string")
        assert self._handler is not None
        try:
            self._handler(args, cwd)
        except Exception as exc:
            logger.warning("single instance: a request could not be handed to the app: {!r}", exc)
            return _reply(False, "the app could not take the request")
        return _reply(True)

    # -- the second instance -----------------------------------------------------------------------------------------------------------------------

    def send(self, args: Iterable[str], cwd: str | os.PathLike[str] | None = None, *, timeout: float | None = None) -> bool:
        """Sends `activate` with `args` and `cwd` (default: this process's) to the instance that holds the lock and waits for its answer; true when it
        said `{"ok": true}`. False (nothing is raised) when it could not be reached, did not answer within `timeout` seconds (default `REPLY_TIMEOUT`) or
        refused the request. A first instance that has the lock but has not bound its socket yet is retried until the timeout."""
        limit = time.monotonic() + (REPLY_TIMEOUT if timeout is None else timeout)
        request = json.dumps({"cmd": "activate", "args": [str(arg) for arg in args], "cwd": os.getcwd() if cwd is None else os.fspath(cwd)}).encode() + b"\n"

        def left() -> float:
            return max(limit - time.monotonic(), 0.001)

        while True:
            sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                sock.settimeout(left())
                sock.connect(str(self.socket_path))
                break
            except (FileNotFoundError, ConnectionRefusedError):
                sock.close()
                if time.monotonic() + _RETRY >= limit:
                    return False
                time.sleep(_RETRY)
            except OSError:
                sock.close()
                return False
        with sock:
            try:
                sock.settimeout(left())
                sock.sendall(request)
                reply = _read_line(sock, 4096)
                return reply is not None and json.loads(reply).get("ok") is True
            except (OSError, ValueError, AttributeError):  # no answer in time, a reset, or an answer that is not what a first instance says
                return False

    # -- the end -----------------------------------------------------------------------------------------------------------------------------------

    def close(self) -> None:
        """Stops listening, removes the socket file and releases the lock. Safe to call twice."""
        if self._wake is not None:
            self._wake[1].send(b"x")
        if self._thread is not None:
            self._thread.join(REPLY_TIMEOUT)
            self._thread = None
        if self._server is not None:
            self._server.close()
            self._server = None
            self.socket_path.unlink(missing_ok=True)  # before the lock goes: the next first instance may start the moment it does
        if self._wake is not None:
            for end in self._wake:
                end.close()
            self._wake = None
        if self._fd is not None:
            os.close(self._fd)
            self._fd = None
