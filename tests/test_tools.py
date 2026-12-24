import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "package/tools"
MAP = "repo-map/map.py"
SEARCH = "code-search/search.py"
EDIT = "code-edit/edit.py"
TEST = "test-runner/run_tests.py"


class CodeCraftTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir="/workspace")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def tool(self, script, *flags, error=False, request=None):
        proc = subprocess.run([sys.executable, "-I", "-B", str(TOOLS / script), *map(str, flags)],
                              input=json.dumps(request) if request is not None else "",
                              capture_output=True, text=True, timeout=12, check=False)
        self.assertEqual(proc.stderr, "")
        self.assertEqual(proc.returncode, int(error), proc.stdout)
        self.assertLessEqual(len(proc.stdout.encode()), 48 * 1024)
        return json.loads(proc.stdout)

    def test_json_options_are_checked_even_when_false(self):
        self.assertIn("help", self.tool(MAP, "--help"))
        bad = self.tool(MAP, request={"path": False}, error=True)
        self.assertIn("error", bad)
        target = self.root / "created"
        request = {"path": str(target), "op": "create", "content": "new", "dry_run": False}
        self.tool(EDIT, request=request)
        self.assertEqual(target.read_text(), "new")

    def test_repo_map_and_filtered_search(self):
        (self.root / "pyproject.toml").touch()
        (self.root / "engine.py").write_text("# before\ndef render():\n    pass\n")
        for name in (".git", "target", "__pycache__", "node_modules"):
            (self.root / name).mkdir()
            (self.root / name / "hidden.py").write_text("def hidden(): pass\n")
        (self.root / "outside").symlink_to("/etc")
        mapped = self.tool(MAP, "--path", self.root)
        self.assertEqual(mapped["file_count"], 2)
        self.assertEqual(mapped["manifests"], ["pyproject.toml"])
        self.assertEqual(mapped["symbols"], [{"path": "engine.py", "line": 2, "name": "render"}])
        request = {"path":str(self.root), "glob":"*.py", "pattern":r"def r\w+", "regex":True, "context":1}
        record, = self.tool(SEARCH, request=request)["matches"]
        self.assertEqual((record["line"], record["before"], record["after"]), (2, ["# before"], ["    pass"]))

    def test_preview_and_atomic_edit(self):
        path = self.root / "code.py"
        request = {"op":"create", "path":str(path), "content":"foo\n", "dry_run":True}
        self.assertFalse(self.tool(EDIT, request=request)["applied"])
        self.assertFalse(path.exists())
        self.tool(EDIT, request={**request, "dry_run":False})
        path.chmod(0o750)
        self.tool(EDIT, "--op", "create", "--content", "new", "--path", path, error=True)
        result = self.tool(EDIT, "--op", "replace", "--old", "foo", "--new", "bar", "--path", path)
        self.assertIn("-foo", result["diff"])
        self.assertEqual(path.read_text(), "bar\n")
        self.assertEqual(path.stat().st_mode & 0o777, 0o750)
        newline_edit = self.tool(EDIT, "--op", "replace", "--old", "bar\n", "--new", "bar",
                                 "--path", path, "--dry-run")
        self.assertIn("No newline at end of file", newline_edit["diff"])
        path.write_text("aaa")
        self.tool(EDIT, "--op", "replace", "--old", "aa", "--new", "a", "--path", path, error=True)
        self.assertEqual(path.read_text(), "aaa")

    def test_containment(self):
        (self.root / "outside").symlink_to("/tmp")
        for name in ("outside", "../.."):
            path = self.root / name
            for script, flags in [(MAP, []), (SEARCH, ["--pattern","file"]), (TEST, []),
                                  (EDIT, ["--op","create","--content","x"])]:
                target = path / "write.txt" if script == EDIT else path
                with self.subTest(script=script, target=target):
                    data = self.tool(script, "--path", target, *flags, error=True)
                    self.assertIn("outside", data["error"])

    def test_bounded_search_and_invalid_expression(self):
        (self.root / "log").write_text(("示" * 200 + "match\n") * 800)
        result = self.tool(SEARCH, "--path", self.root, "--pattern", "match", "--limit", "200", "--context", "4")
        self.assertTrue(result["truncated"])
        self.assertTrue(result["matches"])
        self.assertIn("error", self.tool(SEARCH, "--path", self.root, "--regex", "--pattern", "[", error=True))

    def test_runner_pass_failure_and_timeout(self):
        tests = self.root / "tests"
        tests.mkdir()
        case = tests / "test_value.py"
        case.write_text("import unittest\nclass T(unittest.TestCase):\n    def test_value(self): self.assertTrue(True)\n")
        def run(*args):
            return self.tool(TEST, "--path", self.root, *args)
        result = run()
        self.assertTrue(result["passed"], result)
        self.assertIn("Ran 1 test", result["excerpt"])
        case.write_text("raise ValueError('expected failure')\n")
        result = run("--runner", "unittest")
        self.assertFalse(result["passed"])
        self.assertIn("expected failure", result["excerpt"])
        case.write_text("import time\ntime.sleep(4)\n")
        result = run("--timeout", "1")
        self.assertTrue(result["timed_out"])
        self.assertEqual(result["exit_code"],124)
