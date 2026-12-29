"""Tests for the analyzer. Run with: python -m unittest discover -s analyzer"""
import pathlib
import unittest

from analyze import analyze

SAMPLES = pathlib.Path(__file__).parent / "samples"


def make_log(stage, message, before=""):
    """Builds a small Jenkins log in which one stage failed."""
    return "\n".join([
        before,
        "[Pipeline] { (Declarative: Checkout SCM)",
        "[Pipeline] { (" + stage + ")",
        "#9 1.234 " + message,
        "[Pipeline] { (Next stage)",
        'Stage "Next stage" skipped due to earlier failure(s)',
        "[Pipeline] { (Declarative: Post Actions)",
        "Finished: FAILURE",
    ])


class RealLogs(unittest.TestCase):
    def test_failed_test(self):
        log = (SAMPLES / "test_failure.log").read_text(encoding="utf-8")
        result = analyze(log)
        self.assertEqual(result.stage, "Test")
        self.assertEqual(result.category, "test")
        self.assertIn('expected 200 {"result":6}', result.evidence[0])


class Rules(unittest.TestCase):
    def check(self, message, category, stage="Compile"):
        result = analyze(make_log(stage, message))
        self.assertEqual(result.category, category)
        self.assertEqual(result.stage, stage)
        self.assertEqual(result.evidence, [message])

    def test_code(self):
        self.check("/src/src/router.cpp:9:46: error: expected ';' before '}' token", "code")

    def test_dependency(self):
        self.check("E: Unable to locate package cmakee", "dependency")

    def test_dependency_on_rocky(self):
        self.check("No match for argument: cmakee", "dependency", stage="Compile on Rocky")

    def test_network_on_rocky(self):
        self.check("Error: Failed to download metadata for repo 'baseos'", "network",
                   stage="Compile on Rocky")

    def test_missing_header(self):
        self.check("a.cpp:1:10: fatal error: foo.h: No such file or directory", "dependency")

    def test_network(self):
        self.check("Temporary failure resolving 'archive.ubuntu.com'", "network")

    def test_disk(self):
        self.check("write /src/a.o: no space left on device", "disk")

    def test_deploy(self):
        self.check("Bind for 127.0.0.1:8081 failed: port is already allocated",
                   "deploy", stage="Deploy")

    def test_network_wins_over_the_package_error_it_causes(self):
        log = make_log("Compile", "Temporary failure resolving 'archive.ubuntu.com'\n"
                                  "#9 2.000 E: Unable to locate package g++")
        self.assertEqual(analyze(log).category, "network")

    def test_commit_message_is_ignored(self):
        log = make_log("Compile", "a.cpp:1:1: error: bad",
                       before='Commit message: "Fix connection timed out"')
        self.assertEqual(analyze(log).category, "code")

    def test_unknown(self):
        self.assertEqual(analyze(make_log("Compile", "strange error")).category, "unknown")

    def test_successful_build(self):
        self.assertFalse(analyze("Finished: SUCCESS").failed)


if __name__ == "__main__":
    unittest.main()
