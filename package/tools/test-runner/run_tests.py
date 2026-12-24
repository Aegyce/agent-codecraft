"""Run the project's selected test suite inside its assigned execution sandbox."""
import os
import selectors
import signal
import subprocess
import sys
import time
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from tool_io import Parser, fit_text, run_tool
from workspace_paths import directory, read_text, resolve

RUNNERS = {
    "cargo": ("cargo", "test"),
    "pytest": (sys.executable, "-I", "-m", "pytest"),
    "unittest": (sys.executable, "-I", "-m", "unittest", "discover"),
    "npm": ("npm", "test"),
}


MANIFESTS = {"cargo": ("Cargo.toml", "Cargo.lock"), "npm": ("package.json",),
             "pytest": ("pyproject.toml", "pytest.ini", "setup.cfg", "tox.ini", "conftest.py", "tests"),
             "unittest": ("tests",)}


def detect(path):
    for filename, runner in [("Cargo.toml", "cargo"), ("package.json", "npm"),
                             ("pytest.ini", "pytest"), ("conftest.py", "pytest")]:
        if resolve(path / filename).is_file():
            return runner
    pyproject = resolve(path / "pyproject.toml")
    if pyproject.is_file():
        config = tomllib.loads(read_text(pyproject))
        if not isinstance(config.get("tool", {}), dict):
            raise ValueError("pyproject.toml tool must be a table")
        if "pytest" in config.get("tool", {}):
            return "pytest"
    return "unittest"


def handle(args):
    if not 1 <= args.timeout <= 120:
        raise ValueError("timeout must be 1..120 seconds")
    root = resolve(args.path)
    runner = detect(root) if args.runner == "auto" else args.runner
    for name in MANIFESTS[runner]:
        resolve(root / name)
    # Keep command lookup independent of repository contents and dot PATH entries.
    env = os.environ.copy()
    env["PATH"] = f"{Path(sys.executable).parent}:/usr/local/bin:/usr/bin:/bin"
    argv = list(RUNNERS[runner])
    if runner == "unittest" and resolve(root / "tests").is_dir():
        argv.extend(["-s", "tests"])
    excerpt = bytearray()
    total = 0
    timed_out = False
    deadline = time.monotonic() + args.timeout
    with directory(root) as fd:
        with subprocess.Popen(argv, cwd=f"/proc/self/fd/{fd}", pass_fds=(fd,), env=env,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, start_new_session=True) as child:
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(child.stdout, selectors.EVENT_READ)
                    while selector.get_map():
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            raise TimeoutError
                        if selector.select(remaining):
                            chunk = os.read(child.stdout.fileno(), 8192)
                            if not chunk:
                                break
                            total += len(chunk)
                            excerpt.extend(chunk)
                            del excerpt[:-8192]
                child.wait(timeout=max(0, deadline - time.monotonic()))
            except (TimeoutError, subprocess.TimeoutExpired):
                timed_out = True
            finally:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                child.wait()
    output, clipped = fit_text(excerpt.decode("utf-8", "replace"), 40 * 1024)
    return {"runner": runner, "exit_code": 124 if timed_out else child.returncode,
            "passed": not timed_out and child.returncode == 0, "timed_out": timed_out,
            "truncated": clipped or total > len(excerpt), "excerpt": output}


if __name__ == "__main__":
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--path", default=".")
    parser.add_argument("--runner", choices=("auto", *RUNNERS), default="auto")
    parser.add_argument("--timeout", type=int, default=60)
    sys.exit(run_tool(parser, handle))
