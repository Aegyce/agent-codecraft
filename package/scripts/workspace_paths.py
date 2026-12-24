"""Open resolved workspace paths relative to pinned directory descriptors."""

from contextlib import contextmanager
import os
from pathlib import Path
import stat

ROOT = Path("/workspace")
DIRECTORY = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY


def resolve(value):
    if not value:
        raise ValueError("expected a workspace path")
    if ".." in Path(value).parts:
        raise ValueError("parent traversal is outside the workspace policy")
    path = Path(os.path.realpath(ROOT / value))
    if not path.is_relative_to(ROOT):
        raise ValueError("path is outside /workspace")
    return path


@contextmanager
def directory(path):
    parts = path.relative_to(ROOT).parts
    fd = os.open(ROOT, DIRECTORY)
    try:
        for part in parts:
            child = os.open(part, DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


@contextmanager
def regular_file(path):
    if path == ROOT:
        raise ValueError("expected a regular file")
    with directory(path.parent) as parent:
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError("expected a regular file")
            yield stream


IGNORED = {".git", "target", "node_modules", "__pycache__"}
MAX_BYTES = 512 * 1024


class Tree:
    """Walk plain files and directories only, with bounded directory enumeration."""

    def __init__(self):
        self.truncated = False
        self.visited = 0

    def walk(self, root):
        pending = [root]
        while pending:
            here = pending.pop()
            with directory(here) as fd, os.scandir(fd) as children:
                subdirs = []
                for entry in children:
                    self.visited += 1
                    if self.visited > 12_000:
                        self.truncated = True
                        return
                    if entry.name in IGNORED or entry.is_symlink():
                        continue
                    path = here / entry.name
                    if resolve(path) != path:
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        subdirs.append(path)
                        yield path, True
                    elif entry.is_file(follow_symlinks=False):
                        yield path, False
                pending.extend(sorted(subdirs, reverse=True))


def read_text(path):
    with regular_file(path) as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES or b"\0" in data:
        raise ValueError("file exceeds 512 KiB or contains binary data")
    return data.decode("utf-8")
