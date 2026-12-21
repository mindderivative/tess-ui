"""The file system as the file dialog sees it: a handful of calls, so a test (or an app that browses something that is not the disk) can swap it.

`FileSystem` is the whole interface: `list_dir` (one folder, not its subfolders, each entry with the size and time it has), `is_dir`, `exists`, `make_dir`,
`real_path` (where a path really leads, symlinks followed, so a root can confine browsing), `read_bytes` (the start of a file, for a preview) and the two places a dialog starts from, `home` and `cwd`. `LocalFileSystem`
is the disk. Every failure that a person can cause or meet (a folder that is not readable, has gone, or is a file; a name that is taken) is a `FileSystemError` whose text
is fit to show, and nothing else leaks out of a listing.

A folder is read once, when the dialog enters it, with one `scandir` and one `stat` per entry; nothing walks below it.

The dialog's places sidebar asks one function, `places(fs)`: Home, then Desktop, Documents and Downloads (the folders the person's `user-dirs.dirs` names, else those names
under home) that are there, then the mounted volumes `volumes()` finds. A test swaps `places` (or hands the dialog its own list), or gives `fs` another `home()`.
"""

from __future__ import annotations

import errno
import os
import re
import sys
from dataclasses import dataclass
from typing import Protocol

from tess_ui.i18n import N_, T, translate

__all__ = ["Entry", "FileSystem", "FileSystemError", "LocalFileSystem", "default", "places", "use", "volumes", "xdg_user_dirs"]


class FileSystemError(Exception):
    """A file system call that failed in a way to tell the person: `str(error)` is the sentence, `path` the place it is about."""

    def __init__(self, message: str, path: str = "") -> None:
        super().__init__(message)
        self.path = path


@dataclass(frozen=True, slots=True)
class Entry:
    """One thing in a folder: its `name`, full `path`, whether it is a folder (a link to one is), its `size` in bytes and `modified` time (seconds since
    the epoch; `None` for a folder's size, and for either when the entry cannot be stat'ed, such as a broken link), and whether it is `hidden` (a name that starts with a dot)."""

    name: str
    path: str
    is_dir: bool
    size: int | None
    modified: float | None
    hidden: bool


class FileSystem(Protocol):
    """What the dialog needs of a file system."""

    def list_dir(self, path: str) -> list[Entry]:
        """The entries of the folder `path`, in no particular order. Raises `FileSystemError` when it cannot be read."""
        ...

    def is_dir(self, path: str) -> bool:
        """Whether `path` is a folder (a link to one is)."""
        ...

    def exists(self, path: str) -> bool:
        """Whether there is anything at `path`, a broken link included."""
        ...

    def make_dir(self, path: str) -> None:
        """Makes the folder `path` (its parent must be there). Raises `FileSystemError` when it cannot: the name is taken, or the place is not writable."""
        ...

    def real_path(self, path: str) -> str:
        """`path` with symlinks followed, as a root's check wants it."""
        ...

    def read_bytes(self, path: str, limit: int) -> bytes:
        """The first `limit` bytes of the file `path` (a preview reads a little of a file, never all of a big one). Raises `FileSystemError` when it cannot be read."""
        ...

    def home(self) -> str:
        """The person's home folder."""
        ...

    def cwd(self) -> str:
        """The working folder."""
        ...


def _explain(error: OSError, path: str, what: str) -> FileSystemError:
    """A sentence for an `OSError`, with the place it is about."""
    code = error.errno
    if isinstance(error, PermissionError) or code in (errno.EACCES, errno.EPERM):
        reason = T("permission denied")
    elif isinstance(error, FileNotFoundError) or code == errno.ENOENT:
        reason = T("it is not there any more")
    elif isinstance(error, NotADirectoryError) or code == errno.ENOTDIR:
        reason = T("it is not a folder")
    elif isinstance(error, FileExistsError) or code == errno.EEXIST:
        reason = T("that name is taken")
    else:
        reason = error.strerror or type(error).__name__
    if what == "open":
        return FileSystemError(T("Cannot open {path}: {reason}", path=path, reason=reason), path)
    if what == "create":
        return FileSystemError(T("Cannot create {path}: {reason}", path=path, reason=reason), path)
    return FileSystemError(T("Cannot read {path}: {reason}", path=path, reason=reason), path)


class LocalFileSystem:
    """The disk."""

    def list_dir(self, path: str) -> list[Entry]:
        """The entries of the folder `path`: one `scandir` and one `stat` for each; a failure is a `FileSystemError` in words."""
        found: list[Entry] = []
        try:
            with os.scandir(path) as scan:
                for item in scan:
                    try:
                        is_dir = item.is_dir()  # a link to a folder is one
                    except OSError:
                        is_dir = False
                    size: int | None = None
                    modified: float | None = None
                    try:
                        info = item.stat()
                        modified = info.st_mtime
                        size = None if is_dir else info.st_size
                    except OSError:  # a broken link, or a file that went while we read
                        pass
                    found.append(Entry(item.name, item.path, is_dir, size, modified, item.name.startswith(".")))
        except OSError as error:
            raise _explain(error, path, "open") from None
        return found

    def is_dir(self, path: str) -> bool:
        """Whether `path` is a folder (a link to one is)."""
        return os.path.isdir(path)

    def exists(self, path: str) -> bool:
        """Whether there is anything at `path`, a broken link included."""
        return os.path.lexists(path)

    def make_dir(self, path: str) -> None:
        """Makes the folder `path`; a name that is taken, or a place that will not take it, is a `FileSystemError`."""
        try:
            os.mkdir(path)
        except OSError as error:
            raise _explain(error, path, "create") from None

    def real_path(self, path: str) -> str:
        """`path` with its symlinks followed."""
        return os.path.realpath(path)

    def read_bytes(self, path: str, limit: int) -> bytes:
        """The first `limit` bytes of the file `path`; a file that cannot be read is a `FileSystemError` in words."""
        try:
            with open(path, "rb") as handle:
                return handle.read(limit)
        except OSError as error:
            raise _explain(error, path, "read") from None

    def home(self) -> str:
        """The person's home folder."""
        return os.path.expanduser("~")

    def cwd(self) -> str:
        """The working folder."""
        return os.getcwd()


_default: FileSystem = LocalFileSystem()


def default() -> FileSystem:
    """The file system a dialog uses when it is not given one: the disk, unless `use` put another in its place."""
    return _default


def use(filesystem: FileSystem | None) -> FileSystem:
    """Makes `filesystem` the default (`None` puts the disk back) and returns the one it replaced, so a test can put that back."""
    global _default
    previous = _default
    _default = filesystem if filesystem is not None else LocalFileSystem()
    return previous


# -- the places sidebar ---------------------------------------------------------------------------------------------------------------

#: The fixed places after Home: the name shown, the key of the folder in `user-dirs.dirs`, the icon.
_FIXED_PLACES = ((N_("Desktop"), "DESKTOP", "dock_window"), (N_("Documents"), "DOCUMENTS", "file_document"), (N_("Downloads"), "DOWNLOAD", "download"))
#: Where a Linux desktop mounts removable volumes (`/proc/mounts` lines under these are volumes).
_VOLUME_PARENTS = ("/run/media/", "/media/", "/mnt/")


def xdg_user_dirs(home: str) -> dict[str, str]:
    """The folders `user-dirs.dirs` of the person at `home` names: `{"DESKTOP": "/home/u/Schreibtisch", ...}`, absolute paths only, `$HOME` read as `home`; a key that says home itself
    (the XDG way to switch a folder off) is left out. The file is `$XDG_CONFIG_HOME/user-dirs.dirs` (for the real home, when that is set) or `home/.config/user-dirs.dirs`;
    there is none, or it cannot be read, is `{}`."""
    config = os.environ.get("XDG_CONFIG_HOME", "") if home == os.path.expanduser("~") else ""
    try:
        with open(os.path.join(config or os.path.join(home, ".config"), "user-dirs.dirs"), encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except (OSError, UnicodeError):
        return {}
    found: dict[str, str] = {}
    for line in lines:
        key, _, value = line.strip().partition("=")
        if not (key.startswith("XDG_") and key.endswith("_DIR")):
            continue
        value = value.strip().strip('"')
        if value.startswith("$HOME"):
            value = home + value[len("$HOME"):]
        if os.path.isabs(value) and os.path.normpath(value) != os.path.normpath(home):
            found[key[len("XDG_"):-len("_DIR")]] = os.path.normpath(value)
    return found


def volumes(mounts: str = "/proc/mounts") -> list[dict[str, str]]:
    """The mounted volumes a person would browse, each `{name, path, icon}`: on Windows the drives, on macOS the entries of `/Volumes` (the link to the startup disk left out), elsewhere
    the mount points under `/run/media`, `/media` and `/mnt` that the file `mounts` (the kernel's, `/proc/mounts`) lists, named by their last part. None found, or a list that cannot be read, is `[]`."""
    found: list[dict[str, str]] = []
    if os.name == "nt":
        for drive in getattr(os, "listdrives", lambda: [])():
            found.append({"name": drive.rstrip("\\"), "path": drive, "icon": "folder_outline"})
        return found
    if sys.platform == "darwin":
        try:
            with os.scandir("/Volumes") as scan:
                found = [{"name": item.name, "path": item.path, "icon": "folder_outline"} for item in scan if item.is_dir() and not item.is_symlink()]
        except OSError:
            return []
        return sorted(found, key=lambda volume: volume["name"].lower())
    try:
        with open(mounts, encoding="utf-8", errors="replace") as handle:
            lines = handle.read().splitlines()
    except OSError:
        return []
    for line in lines:
        fields = line.split()
        if len(fields) < 2:
            continue
        point = re.sub(r"\\([0-7]{3})", lambda code: chr(int(code.group(1), 8)), fields[1])  # a space is written \040
        if point.startswith(_VOLUME_PARENTS) and point.rstrip("/") not in {parent.rstrip("/") for parent in _VOLUME_PARENTS}:
            found.append({"name": os.path.basename(point.rstrip("/")), "path": os.path.normpath(point), "icon": "folder_outline"})
    return found


def places(fs: FileSystem | None = None) -> list[dict[str, str]]:
    """What the file dialog's places sidebar offers when its app gave none: each `{name, path, icon}`. Home first, then Desktop, Documents and Downloads that are folders (where the
    person's `user-dirs.dirs` puts them, else under home; one that is home itself, or listed twice, is left out), then the mounted `volumes()`. `fs` says which home and which folders exist."""
    fs = fs if fs is not None else default()
    home = os.path.normpath(fs.home())
    configured = xdg_user_dirs(home)
    found = [{"name": T("Home"), "path": home, "icon": "home"}] if fs.is_dir(home) else []
    for name, key, icon in _FIXED_PLACES:
        path = configured.get(key) or os.path.join(home, name)
        if fs.is_dir(path) and all(path != place["path"] for place in found):
            found.append({"name": translate(name), "path": path, "icon": icon})
    found.extend(volume for volume in volumes() if all(volume["path"] != place["path"] for place in found))
    return found
