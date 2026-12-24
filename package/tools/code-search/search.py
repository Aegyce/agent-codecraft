"""Search UTF-8 source lines in the assigned workspace."""
import fnmatch
import re
import signal
import sys
from argparse import BooleanOptionalAction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from tool_io import Parser, encode, run_tool
from workspace_paths import Tree, read_text, resolve


def handle(args):
    if not args.pattern or len(args.pattern) > 512:
        raise ValueError("pattern must contain 1 to 512 characters")
    if not 0 <= args.context <= 4 or not 1 <= args.limit <= 200:
        raise ValueError("context must be 0..4 and limit must be 1..200")
    root = resolve(args.path)
    tree = Tree()
    result = {"matches": [], "skipped_files": 0, "truncated": False}
    budget = 44 * 1024

    def deadline(*_):
        raise TimeoutError("search time limit reached")

    signal.signal(signal.SIGALRM, deadline)
    signal.alarm(5)
    try:
        expression = re.compile(args.pattern if args.regex else re.escape(args.pattern))
        files = tree.walk(root) if root.is_dir() else [(root, False)]
        base = root if root.is_dir() else root.parent
        for path, is_dir in files:
            name = str(path.relative_to(base))
            if is_dir or not (fnmatch.fnmatchcase(name, args.glob) or fnmatch.fnmatchcase(path.name, args.glob)):
                continue
            try:
                lines = read_text(path).splitlines()
            except (OSError, ValueError):
                result["skipped_files"] += 1
                continue
            for idx, line in enumerate(lines):
                hit = expression.search(line)
                if hit is None:
                    continue
                start = max(0, idx - args.context)
                end = min(len(lines), idx + args.context + 1)
                column = max(0, hit.start() - 80)
                record = {"path": name, "line": idx + 1, "column": hit.start() + 1,
                          "text": line[column:column + 320], "before": [x[:160] for x in lines[start:idx]],
                          "after": [x[:160] for x in lines[idx + 1:end]]}
                size = len(encode(record)) + 1
                if len(result["matches"]) >= args.limit or size > budget:
                    result["truncated"] = True
                    return result
                result["matches"].append(record)
                budget -= size
    except re.error as exc:
        raise ValueError(f"invalid regular expression: {exc}") from exc
    except TimeoutError:
        result["truncated"] = True
        result["reason"] = "search time limit reached"
    finally:
        signal.alarm(0)
    result["truncated"] |= tree.truncated
    return result


if __name__ == "__main__":
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--path", default=".")
    parser.add_argument("--pattern", required=True)
    parser.add_argument("--glob", default="*")
    parser.add_argument("--regex", action=BooleanOptionalAction, default=False)
    parser.add_argument("--context", type=int, default=1)
    parser.add_argument("--limit", type=int, default=50)
    sys.exit(run_tool(parser, handle))
