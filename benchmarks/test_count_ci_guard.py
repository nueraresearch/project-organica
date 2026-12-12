"""Fail CI if the recorded-test-count step is removed, renamed, disabled or weakened.

The count step is the only check that can notice a stale count. The in-suite
test compares the two documents with the record, not the record with a fresh
collection, because a suite that compared itself with the record would deadlock
the recorder on every run that adds a test. So a silent edit that deletes the
step, comments it out, renames it, skips it with ``if: false``, lets it fail with
``continue-on-error: true`` or scopes it away from Linux would leave the workflow
green while the published number stopped being the suite's own.

    python -m benchmarks.test_count_ci_guard --check
    python -m benchmarks.test_count_ci_guard --self-test

The step runs on the Linux leg, because that is where the count is recorded. The
scope is declared here, so narrowing or widening it is an edit to this guard and
not a quiet change to the workflow.

The guard is intentionally standard-library only. It reads the workflow as text
and matches the YAML step block without importing a YAML parser.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"
STEP_NAME = "Recorded test count"
COMMANDS = ("python -m benchmarks.test_count --check",)
#: The one condition the step may carry. Absent is also allowed.
ALLOWED_IF = "runner.os == 'Linux'"
STEP = re.compile(
    r"^      - name: (?P<name>.+?)\n(?P<body>.*?)(?=^      - name: |\Z)",
    re.MULTILINE | re.DOTALL,
)


def steps(text: str) -> list[tuple[str, str]]:
    """Return ``(name, body)`` for every six-space-indented workflow step."""
    return [(match.group("name").strip(), match.group("body"))
            for match in STEP.finditer(text)]


def count_problems(text: str) -> list[str]:
    """Why the workflow does not contain one live, fail-closed count step."""
    found: list[str] = []
    matches = [body for name, body in steps(text) if name == STEP_NAME]
    if not matches:
        return ["the recorded test count step is missing"]
    if len(matches) > 1:
        found.append("the recorded test count step appears more than once")
    body = matches[0]
    if not re.search(r"^\s+run:", body, re.MULTILINE):
        found.append("the recorded test count step has no run")
    if re.search(r"^\s+if:\s*(?:false|\$\{\{\s*false\s*\}\})", body,
                 re.MULTILINE | re.IGNORECASE):
        found.append("the recorded test count step is disabled with if: false")
    else:
        condition = re.search(r"^\s+if:\s*(?P<value>.*?)\s*$", body, re.MULTILINE)
        if condition and condition.group("value") != ALLOWED_IF:
            found.append(
                "the recorded test count step is scoped by %r; the count is recorded on "
                "Linux, so the scope must be %r or absent"
                % (condition.group("value"), ALLOWED_IF)
            )
    if re.search(r"^\s+continue-on-error:\s*(?:true|\$\{\{\s*true\s*\}\})\s*$",
                 body, re.MULTILINE | re.IGNORECASE):
        found.append("the recorded test count step permits failure with continue-on-error")
    # The command may stand on its own line in a run block, or follow ``run:``
    # inline; both forms run it, and a chained command runs something else.
    lines = [line.strip() for line in body.splitlines()]
    for command in COMMANDS:
        if command not in lines and "run: " + command not in lines:
            found.append("the recorded test count step is missing the exact command %r"
                         % command)
    return found


def self_test() -> list[str]:
    """Prove the guard rejects the silent-removal shapes it claims to catch."""
    found: list[str] = []
    valid = (
        "      - name: Other\n"
        "        run: echo other\n"
        "      - name: %s\n"
        "        if: %s\n"
        "        run: %s\n"
    ) % (STEP_NAME, ALLOWED_IF, COMMANDS[0])
    if count_problems(valid):
        found.append("a valid count step is rejected: %r" % count_problems(valid))
    if not count_problems(valid.replace("      - name: %s\n" % STEP_NAME, "")):
        found.append("a removed count step is accepted")
    renamed = valid.replace(STEP_NAME, "Count (renamed)")
    if not count_problems(renamed):
        found.append("a renamed count step is accepted")
    commented = valid.replace(
        "        run: " + COMMANDS[0],
        "        run: |\n          # " + COMMANDS[0],
    )
    if not any("exact command" in problem for problem in count_problems(commented)):
        found.append("a commented-out count command is accepted")
    disabled = valid.replace(
        "      - name: %s\n" % STEP_NAME,
        "      - name: %s\n        if: false\n" % STEP_NAME,
    )
    if not any("if: false" in problem for problem in count_problems(disabled)):
        found.append("a count step disabled with if: false is accepted")
    tolerant = valid.replace(
        "      - name: %s\n" % STEP_NAME,
        "      - name: %s\n        continue-on-error: true\n" % STEP_NAME,
    )
    if not any("continue-on-error" in problem for problem in count_problems(tolerant)):
        found.append("a count step with continue-on-error: true is accepted")
    no_run = valid.replace("        run: %s\n" % COMMANDS[0], "")
    if not any("no run" in problem for problem in count_problems(no_run)):
        found.append("a count step without a run is accepted")
    duplicated = valid + valid.split("      - name: Other\n", 1)[1]
    if not any("more than once" in problem for problem in count_problems(duplicated)):
        found.append("a duplicated count step is accepted")
    rescoped = valid.replace(ALLOWED_IF, "runner.os == 'Windows'")
    if not any("scoped by" in problem for problem in count_problems(rescoped)):
        found.append("a count step moved off the Linux leg is accepted")
    unconditional_pass = valid.replace(COMMANDS[0], COMMANDS[0] + " || true")
    if not any("exact command" in problem
               for problem in count_problems(unconditional_pass)):
        found.append("a count command that cannot fail is accepted")
    return found


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        found = self_test()
        for problem in found:
            print("FAIL:", problem)
        if not found:
            print("test count CI guard self-test: pass")
        return 1 if found else 0

    if not WORKFLOW.exists():
        print("FAIL: the workflow is missing: %s" % WORKFLOW)
        return 1
    found = count_problems(WORKFLOW.read_text(encoding="utf-8"))
    if found:
        for problem in found:
            print("FAIL:", problem)
        return 1
    print("test count CI guard: pass; count step present and fail-closed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
