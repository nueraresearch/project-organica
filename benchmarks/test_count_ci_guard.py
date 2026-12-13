"""Fail CI if the recorded-test-count step is removed, renamed, disabled or weakened.

The count step is the only check that can notice a stale count. The in-suite
test compares the two documents with the record, not the record with a fresh
collection, because a suite that compared itself with the record would deadlock
the recorder on every run that adds a test. So a silent edit that deletes the
step, comments it out, renames it, skips it with ``if: false``, lets it fail with
``continue-on-error: true`` or scopes it away from Linux would leave the workflow
green while the published number stopped being the suite's own.

The guard also pins *itself*: the step that runs this guard must stay present
and fail-closed too, or the protection above is one quiet edit from being gone.

    python -m benchmarks.test_count_ci_guard --check
    python -m benchmarks.test_count_ci_guard --self-test

The count step runs on the Linux leg, because that is where the count is
recorded. The scope is declared here, so narrowing or widening it is an edit to
this guard and not a quiet change to the workflow. The scope line must be
present and exact; omitting it widens the step to every leg.

The guard step is judged by the same rule, with one difference: it may also
carry no scope. It may not carry any other scope. A Windows-only guard never
runs beside the count, so the guard would pass by being absent from the leg
that needs it.

The workflow's own triggers are checked too. Deleting ``on: push`` or
``on: pull_request`` stops every check in the file, including this guard, so a
tamper that removes a trigger leaves nothing behind to notice the removal.

The guard is intentionally standard-library only. It reads the workflow as text
and matches the YAML step block without importing a YAML parser.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"

# The step whose removal would let the published count go stale.
STEP_NAME = "Recorded test count"
COMMANDS = ("python -m benchmarks.test_count --check",)
#: The one condition either step may carry. The count step must carry it
#: exactly; the guard step may omit it.
ALLOWED_IF = "runner.os == 'Linux'"

# How strictly a step's ``if:`` line is judged.
SCOPE_REQUIRED = "required"  # the line must be present and exact
SCOPE_OPTIONAL = "optional"  # absent is fine; any other value is not

# The workflow must keep running on these events, or nothing runs at all.
REQUIRED_EVENTS = ("push", "pull_request")

# The step that runs this guard. If it goes, nothing checks the count step,
# and it must run on the Linux leg, or it cannot check the count step there.
GUARD_STEP_NAME = "Test count CI guard"
GUARD_COMMANDS = (
    "python -m benchmarks.test_count_ci_guard --check",
    "python -m benchmarks.test_count_ci_guard --self-test",
)

STEP = re.compile(
    r"^      - name: (?P<name>.+?)\n(?P<body>.*?)(?=^      - name: |\Z)",
    re.MULTILINE | re.DOTALL,
)


def steps(text: str) -> list[tuple[str, str]]:
    """Return ``(name, body)`` for every six-space-indented workflow step."""
    return [(match.group("name").strip(), match.group("body"))
            for match in STEP.finditer(text)]


def event_problems(text: str) -> list[str]:
    """Why the workflow would not run on every event the count needs."""
    lines = text.splitlines()
    header = next((index for index, line in enumerate(lines)
                   if line.startswith("on:")), None)
    if header is None:
        return ["the workflow has no on: triggers"]

    found: list[str] = []
    names: set[str] = set()
    inline = lines[header][len("on:"):].split("#", 1)[0].strip()
    if inline:
        # `on: push` and `on: [push, pull_request]` name their events on the
        # header line, so there is no block to read.
        names = {part.strip("'\"") for part in re.split(r"[\[\],\s]+", inline)
                 if part.strip("'\"")}
    else:
        # The block names one event per entry. An entry indented deeper than
        # the first one belongs to the entry above it.
        entries = []
        for line in lines[header + 1:]:
            entry = line.strip()
            if entry and not line.startswith(" "):
                break
            if entry and not entry.startswith("#"):
                entries.append((len(line) - len(line.lstrip(" ")), entry))
        level = min((width for width, _ in entries), default=0)
        for width, entry in entries:
            if width != level:
                continue
            match = re.match(r"^(?P<name>[A-Za-z_]+):(?:\s|$)", entry)
            if match is None:
                # An entry this guard cannot read is a failure, not a pass.
                found.append("the on: block has an entry the guard cannot "
                             "read: %r" % entry)
                continue
            names.add(match.group("name"))

    for event in REQUIRED_EVENTS:
        if event not in names:
            found.append("the workflow does not run on %s; every check in it "
                         "stops running" % event)
    return found


def _step_problems(name: str, commands: tuple[str, ...],
                   body: str, scope: str) -> list[str]:
    found: list[str] = []
    if not re.search(r"^\s+run:", body, re.MULTILINE):
        found.append("the %s step has no run" % name)
    if re.search(r"^\s+if:\s*(?:false|\$\{\{\s*false\s*\}\})", body,
                 re.MULTILINE | re.IGNORECASE):
        found.append("the %s step is disabled with if: false" % name)
    if re.search(r"^\s+continue-on-error:\s*(?:true|\$\{\{\s*true\s*\}\})\s*$",
                 body, re.MULTILINE | re.IGNORECASE):
        found.append("the %s step permits failure with continue-on-error" % name)
    lines = [line.strip() for line in body.splitlines()]
    for command in commands:
        if command not in lines and "run: " + command not in lines:
            found.append("the %s step is missing the exact command %r"
                         % (name, command))
    condition = re.search(r"^\s+if:\s*(?P<value>.*?)\s*$", body, re.MULTILINE)
    if condition is None:
        if scope == SCOPE_REQUIRED:
            found.append(
                "the %s step is missing its if: scope; the count is recorded "
                "on Linux, so the scope must be %r" % (name, ALLOWED_IF))
    elif condition.group("value") != ALLOWED_IF:
        found.append(
            "the %s step is scoped by %r; it must run on Linux, so the scope "
            "must be %r or absent"
            % (name, condition.group("value"), ALLOWED_IF))
    return found


def count_problems(text: str) -> list[str]:
    """Why the workflow does not contain one live, fail-closed count step."""
    found = event_problems(text)

    # The count step itself.
    count_matches = [body for n, body in steps(text) if n == STEP_NAME]
    if not count_matches:
        found.append("the recorded test count step is missing")
        return found
    if len(count_matches) > 1:
        found.append("the recorded test count step appears more than once")
    found.extend(_step_problems(STEP_NAME, COMMANDS, count_matches[0],
                               SCOPE_REQUIRED))

    # The guard step that runs this guard.
    guard_matches = [body for n, body in steps(text) if n == GUARD_STEP_NAME]
    if not guard_matches:
        found.append("the test count CI guard step is missing")
        return found
    if len(guard_matches) > 1:
        found.append("the test count CI guard step appears more than once")
    found.extend(_step_problems(GUARD_STEP_NAME, GUARD_COMMANDS,
                               guard_matches[0], SCOPE_OPTIONAL))

    return found


def self_test() -> list[str]:
    """Prove the guard rejects the silent-removal shapes it claims to catch."""
    found: list[str] = []

    def accepts(label: str, text: str) -> None:
        problems = count_problems(text)
        if problems:
            found.append("%s is rejected: %r" % (label, problems))

    def catches(label: str, text: str, needle: str) -> None:
        problems = count_problems(text)
        if not any(needle in problem for problem in problems):
            found.append("%s is not named as a problem; got %r"
                         % (label, problems))

    count_step = (
        "      - name: %s\n"
        "        if: %s\n"
        "        run: %s\n"
    ) % (STEP_NAME, ALLOWED_IF, COMMANDS[0])
    guard_step = (
        "      - name: %s\n"
        "        run: |\n"
        "          %s\n"
        "          %s\n"
    ) % (GUARD_STEP_NAME, GUARD_COMMANDS[0], GUARD_COMMANDS[1])
    guard_on_linux = (
        "      - name: %s\n"
        "        if: %s\n"
        "        run: |\n"
        "          %s\n"
        "          %s\n"
    ) % (GUARD_STEP_NAME, ALLOWED_IF, GUARD_COMMANDS[0], GUARD_COMMANDS[1])
    other_step = "      - name: Other\n        run: echo other\n"
    triggers = (
        "name: tests\n"
        "\n"
        "on:\n"
        "  push:\n"
        "  pull_request:\n"
    )
    both = triggers + other_step + count_step + guard_step

    # The controls that must pass: both steps present, complete and fail-closed.
    accepts("the committed shape", both)
    accepts("the committed shape with the guard on the Linux leg",
            triggers + other_step + count_step + guard_on_linux)
    accepts("the workflow with its triggers written inline",
            "on: [push, pull_request]\n" + other_step + count_step + guard_step)

    # The workflow must keep running on a push and on a pull request.
    catches("a workflow without on: push",
            both.replace("  push:\n", ""),
            "does not run on push")
    catches("a workflow without on: pull_request",
            both.replace("  pull_request:\n", ""),
            "does not run on pull_request")
    catches("a workflow with no on: block",
            both.replace("on:\n  push:\n  pull_request:\n", ""),
            "no on: triggers")
    catches("an on: entry written as a list item",
            both.replace("  push:\n", "  - push\n"),
            "cannot read")
    catches("an on: entry the guard cannot read",
            both.replace("  push:\n", "  push disabled\n"),
            "cannot read")

    # Each step can go on its own, and removing the guard name line can leave
    # the guard's body behind, so test both removal shapes.
    catches("a removed count step", other_step + guard_step,
            "the recorded test count step is missing")
    catches("a removed guard step", other_step + count_step,
            "the test count CI guard step is missing")
    catches("a removed guard name line",
            (other_step + count_step
             + guard_step.replace("      - name: %s\n" % GUARD_STEP_NAME, "")),
            "the test count CI guard step is missing")

    # Count step removals and weakenings.
    catches("a renamed count step",
            both.replace(STEP_NAME, "Count (renamed)"),
            "the recorded test count step is missing")
    catches("a commented-out count command",
            both.replace("        run: " + COMMANDS[0],
                         "        run: |\n          # " + COMMANDS[0]),
            "exact command")
    catches("a count step disabled with if: false",
            both.replace("      - name: %s\n" % STEP_NAME,
                         "      - name: %s\n        if: false\n" % STEP_NAME),
            "if: false")
    catches("a count step with continue-on-error: true",
            both.replace("      - name: %s\n" % STEP_NAME,
                         "      - name: %s\n        continue-on-error: true\n" % STEP_NAME),
            "continue-on-error")
    catches("a count step without a run",
            both.replace("        run: %s\n" % COMMANDS[0], ""),
            "no run")
    catches("a duplicated count step",
            other_step + count_step + count_step + guard_step,
            "the recorded test count step appears more than once")
    catches("a count step moved off the Linux leg",
            both.replace(ALLOWED_IF, "runner.os == 'Windows'"),
            "scoped by")
    catches("a count step with no scope line",
            both.replace("        if: %s\n" % ALLOWED_IF, ""),
            "missing its if:")
    catches("a count command that cannot fail",
            both.replace(COMMANDS[0], COMMANDS[0] + " || true"),
            "exact command")

    # Guard step removals and weakenings.
    catches("a renamed guard step",
            both.replace(GUARD_STEP_NAME, "Guard (renamed)"),
            "the test count CI guard step is missing")
    catches("a commented-out guard command",
            both.replace("          " + GUARD_COMMANDS[0],
                         "          # " + GUARD_COMMANDS[0]),
            "exact command")
    catches("a guard step disabled with if: false",
            both.replace("      - name: %s\n" % GUARD_STEP_NAME,
                         "      - name: %s\n        if: false\n" % GUARD_STEP_NAME),
            "if: false")
    catches("a guard step with continue-on-error: true",
            both.replace("      - name: %s\n" % GUARD_STEP_NAME,
                         "      - name: %s\n        continue-on-error: true\n" % GUARD_STEP_NAME),
            "continue-on-error")
    catches("a guard step without a run",
            both.replace("        run: |\n          %s\n          %s\n"
                         % (GUARD_COMMANDS[0], GUARD_COMMANDS[1]), ""),
            "no run")
    catches("a guard step moved off the Linux leg",
            other_step + count_step
            + guard_on_linux.replace(ALLOWED_IF, "runner.os == 'Windows'"),
            "scoped by")
    catches("a duplicated guard step",
            other_step + count_step + guard_step + guard_step,
            "the test count CI guard step appears more than once")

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
