"""Preview or atomically apply a single edit in the workspace."""
import difflib
import fcntl
import os
import secrets
import stat
import sys
from argparse import BooleanOptionalAction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from tool_io import LIMIT, Parser, fit_text, run_tool
from workspace_paths import MAX_BYTES, directory, read_text, resolve


def revision(parent, name):
    info = os.stat(name, dir_fd=parent, follow_symlinks=False)
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("expected a regular file")
    return (info.st_dev, info.st_ino, info.st_ctime_ns, info.st_size), info.st_mode & 0o777


def preview(before, after, old_name, new_name):
    lines = difflib.unified_diff(before.splitlines(keepends=True), after.splitlines(keepends=True),
                                 old_name, new_name)
    # Unified diff uses an explicit marker for a changed final line without a newline.
    chunks = []
    length = 0
    for line in lines:
        if not line.endswith("\n"):
            line += "\n\\ No newline at end of file\n"
        chunks.append(line[:LIMIT])
        length += len(line)
        if length >= LIMIT:
            break
    diff, clipped = fit_text("".join(chunks), LIMIT - 1024)
    return diff, clipped or length >= LIMIT


def handle(args):
    path = resolve(args.path)
    with directory(path.parent) as parent:
        # Serialize read/modify/write operations issued by this tool for sibling files.
        fcntl.flock(parent, fcntl.LOCK_EX)
        if args.op == "create":
            if args.content is None or args.old is not None or args.new is not None:
                raise ValueError("create requires content only")
            try:
                os.stat(path.name, dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                raise ValueError("file already exists")
            before, after = "", args.content
            mode = 0o644
        else:
            if not args.old or args.new is None or args.content is not None:
                raise ValueError("replace requires nonempty old text and a replacement")
            expected, mode = revision(parent, path.name)
            before = read_text(path)
            index = before.find(args.old)
            if index < 0 or before.find(args.old, index + 1) != -1:
                raise ValueError("old text must match exactly once")
            after = before[:index] + args.new + before[index + len(args.old):]
        data = after.encode("utf-8")
        if len(data) > MAX_BYTES or b"\0" in data:
            raise ValueError("output must be a UTF-8 text file of at most 512 KiB")
        old_name = "/dev/null" if args.op == "create" else str(path)
        diff, truncated = preview(before, after, old_name, str(path))
        changed = args.op == "create" or before != after
        if changed and not args.dry_run:
            temp = f".codecraft-{secrets.token_hex(12)}"
            fd = os.open(temp, os.O_WRONLY | os.O_NOFOLLOW | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=parent)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fchmod(stream.fileno(), mode)
                    os.fsync(stream.fileno())
                if args.op == "create":
                    os.link(temp, path.name, src_dir_fd=parent, dst_dir_fd=parent, follow_symlinks=False)
                else:
                    if revision(parent, path.name)[0] != expected:
                        raise ValueError("file changed while preparing the edit")
                    os.replace(temp, path.name, src_dir_fd=parent, dst_dir_fd=parent)
                os.fsync(parent)
            finally:
                try:
                    os.unlink(temp, dir_fd=parent)
                except FileNotFoundError:
                    pass
        return {"changed": changed, "applied": changed and not args.dry_run,
                "dry_run": args.dry_run, "diff": diff, "truncated": truncated}


if __name__ == "__main__":
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--op", choices=("replace", "create"), required=True)
    parser.add_argument("--path", required=True)
    parser.add_argument("--old")
    parser.add_argument("--new")
    parser.add_argument("--content")
    parser.add_argument("--dry-run", action=BooleanOptionalAction, default=False)
    sys.exit(run_tool(parser, handle))
