"""Summarize the tree, manifests and declarations under a workspace directory."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from tool_io import Parser, encode, run_tool
from workspace_paths import Tree, read_text, resolve

MANIFESTS = {"Cargo.toml", "pyproject.toml", "package.json"}
SYMBOL = re.compile(r"^\s*(?:(?:pub(?:\([^)]*\))?|export|default|async)\s+)*(?:def|class|fn|struct|enum|trait|function|interface)\s+(\w+)")


def handle(args):
    root = resolve(args.path)
    tree = Tree()
    result = {"directories": [], "manifests": [], "symbols": [], "file_count": 0,
              "directory_count": 0, "symbols_scanned_files": 0, "truncated": False}
    budgets = {"directories": 10000, "manifests": 8000, "symbols": 24000}

    def add(key, item):
        size = len(encode(item)) + 1
        if size <= budgets[key]:
            result[key].append(item)
            budgets[key] -= size
        else:
            result["truncated"] = True

    for path, is_dir in tree.walk(root):
        relative = str(path.relative_to(root))
        if is_dir:
            result["directory_count"] += 1
            add("directories", relative)
            continue
        result["file_count"] += 1
        if path.name in MANIFESTS:
            add("manifests", relative)
        if path.suffix not in {".py", ".rs", ".js", ".ts", ".tsx", ".jsx"}:
            continue
        if budgets["symbols"] < 80 or result["symbols_scanned_files"] >= 100:
            result["truncated"] = True
            continue
        result["symbols_scanned_files"] += 1
        try:
            lines = read_text(path).splitlines()
        except (OSError, ValueError):
            result["truncated"] = True
            continue
        for number, line in enumerate(lines, 1):
            if match := SYMBOL.match(line):
                add("symbols", {"path": relative, "line": number, "name": match[1]})

    result["truncated"] |= tree.truncated
    return result


if __name__ == "__main__":
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--path", default=".")
    sys.exit(run_tool(parser, handle))
