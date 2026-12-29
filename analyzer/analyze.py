"""Reads a failed Jenkins build log and explains why the build failed.

Usage:
    python analyzer/analyze.py analyzer/samples/test_failure.log
    python analyzer/analyze.py some.log --json
"""
import argparse
import json
import re
from dataclasses import asdict, dataclass, field

# Each rule is: category, pattern to look for, suggested fix.
# Order matters. A network problem often causes a "package not found" message
# as well, so the root cause has to be checked first.
RULES = [
    ("disk",
     r"no space left on device",
     "Free some disk space, for example with: docker system prune"),
    ("network",
     r"temporary failure (in name resolution|resolving)|could not resolve|"
     r"connection (timed out|refused|reset)|network is unreachable|"
     r"i/o timeout|tls handshake timeout|no such host|failed to fetch|"
     r"failed to download metadata",
     "Check the internet connection, DNS and proxy, then run the build again."),
    ("dependency",
     r"unable to locate package|has no installation candidate|"
     r"no match for argument|unable to find a match|"
     r"version '.+' for '.+' was not found|"
     r"fatal error: .+: no such file or directory|"
     r"could not find a package configuration file|cannot find -l",
     "Check the package or header name and version, and that the Dockerfile installs it."),
    ("test",
     r"\bFAIL: |the following tests failed",
     "Compare the expected and actual values, then fix the code or the test."),
    ("code",
     r": error: |undefined reference to|cmake error",
     "Open the file and line shown in the evidence and fix the error."),
    ("deploy",
     r"port is already allocated|service did not become healthy|"
     r"container name .+ is already in use",
     "Check that the port is free, and read the service log with: docker logs buildguard"),
]

UNKNOWN_FIX = "No rule matched. Read the log and add a new rule for this failure."
MAX_EVIDENCE = 5


@dataclass
class Result:
    failed: bool
    stage: str = ""
    category: str = ""
    suggestion: str = ""
    evidence: list = field(default_factory=list)


def split_stages(log):
    """Returns [(stage name, lines)] in the order the stages ran."""
    stages = []
    for line in log.splitlines():
        start = re.match(r"\[Pipeline\] \{ \((.+)\)$", line)
        if start:
            stages.append((start.group(1), []))
        elif stages:
            stages[-1][1].append(line)
    return stages


def find_failed_stage(stages):
    """The failed stage is the last one that ran before Jenkins began skipping."""
    failed = ("", [])
    for name, lines in stages:
        if name == "Declarative: Post Actions":
            break
        if any("skipped due to earlier failure" in line for line in lines):
            break
        failed = (name, lines)
    return failed


def clean(line):
    """Removes Docker's step number and timer: '#10 0.826 FAIL: x' -> 'FAIL: x'."""
    return re.sub(r"^(#\d+ )?(\d+\.\d+ )?", "", line).strip()


def analyze(log):
    if not re.search(r"^Finished: FAILURE", log, re.MULTILINE):
        return Result(failed=False)

    # Only the failed stage is searched, so a word such as "timeout" in a
    # commit message or in another stage cannot lead to a wrong answer.
    stage, lines = find_failed_stage(split_stages(log))
    if not stage:
        # The pipeline broke before any stage began, so search everything.
        lines = log.splitlines()
    lines = [clean(line) for line in lines]

    for category, pattern, suggestion in RULES:
        matches = [line for line in lines if re.search(pattern, line, re.IGNORECASE)]
        if matches:
            evidence = list(dict.fromkeys(matches))[:MAX_EVIDENCE]  # no repeats
            return Result(True, stage, category, suggestion, evidence)

    last_errors = [line for line in lines if "error" in line.lower()][-MAX_EVIDENCE:]
    return Result(True, stage, "unknown", UNKNOWN_FIX, last_errors)


def print_result(result):
    if not result.failed:
        print("This build did not fail.")
        return
    print(f"Failed stage : {result.stage or 'before the first stage'}")
    print(f"Cause        : {result.category}")
    print("Evidence     :")
    for line in result.evidence:
        print(f"  - {line}")
    print(f"Suggested fix: {result.suggestion}")


def main():
    parser = argparse.ArgumentParser(description="Explain a failed Jenkins build.")
    parser.add_argument("logfile")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args()

    with open(args.logfile, encoding="utf-8", errors="replace") as file:
        result = analyze(file.read())

    if args.json:
        print(json.dumps(asdict(result), indent=2))
    else:
        print_result(result)


if __name__ == "__main__":
    main()
