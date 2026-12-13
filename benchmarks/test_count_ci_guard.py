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

The same holds for the two steps around the checks: ``Install`` and
``Test suite``. A suite step that stops running pytest, or an install step
that stops installing the package, leaves the count with nothing to compare
against, and every guard above it still passes. The suite step must run
``python -m pytest tests -q``, the command the recorder runs.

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
COUNT_STEP_NAME = "Recorded test count"
COUNT_COMMANDS = ("python -m benchmarks.test_count --check",)
#: The one condition any step may carry. The count step must carry it
#: exactly; the other steps may omit it.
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

# The steps that install the package and run the suite. Without them the count
# has nothing to compare against.
INSTALL_STEP_NAME = "Install"
INSTALL_COMMANDS = (
    "python -m pip install --upgrade pip",
    'python -m pip install -e ".[dev]"',
)
SUITE_STEP_NAME = "Test suite"
#: The command the count recorder runs, so CI and the record cover the same tests.
SUITE_COMMANDS = ("python -m pytest tests -q",)

# Every step the workflow must keep, with the commands it must run and how
# strictly its scope is judged. A step that goes, or that stops running its
# command, means the count or the suite stops being checked.
REQUIRED_STEPS = (
    (COUNT_STEP_NAME, COUNT_COMMANDS, SCOPE_REQUIRED),
    (GUARD_STEP_NAME, GUARD_COMMANDS, SCOPE_OPTIONAL),
    (INSTALL_STEP_NAME, INSTALL_COMMANDS, SCOPE_OPTIONAL),
    (SUITE_STEP_NAME, SUITE_COMMANDS, SCOPE_OPTIONAL),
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
    disabled = re.search(r"^\s+if:\s*(?:false|\$\{\{\s*false\s*\}\})", body,
                         re.MULTILINE | re.IGNORECASE)
    if disabled:
        found.append("the %s step is disabled with if: false" % name)
    if re.search(r"^\s+continue-on-error:\s*(?:true|\$\{\{\s*true\s*\}\})\s*$",
                 body, re.MULTILINE | re.IGNORECASE):
        found.append("the %s step permits failure with continue-on-error" % name)
    lines = [line.strip() for line in body.splitlines()]
    for command in commands:
        if command not in lines and "run: " + command not in lines:
            found.append("the %s step is missing the exact command %r"
                         % (name, command))
    if not disabled:
        condition = re.search(r"^\s+if:\s*(?P<value>.*?)\s*$", body, re.MULTILINE)
        if condition is None:
            if scope == SCOPE_REQUIRED:
                found.append(
                    "the %s step is missing its if: scope; the count is "
                    "recorded on Linux, so the scope must be %r"
                    % (name, ALLOWED_IF))
        elif condition.group("value") != ALLOWED_IF:
            found.append(
                "the %s step is scoped by %r; it must run on Linux, so the "
                "scope must be %r or absent"
                % (name, condition.group("value"), ALLOWED_IF))
    return found


def count_problems(text: str) -> list[str]:
    """Why the workflow does not keep every required step live and fail-closed."""
    found = event_problems(text)
    for name, commands, scope in REQUIRED_STEPS:
        matches = [body for step_name, body in steps(text) if step_name == name]
        if not matches:
            found.append("the %s step is missing" % name)
            continue
        if len(matches) > 1:
            found.append("the %s step appears more than once" % name)
        found.extend(_step_problems(name, commands, matches[0], scope))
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

    def block(name: str, commands: tuple[str, ...],
              if_line: str | None = None) -> str:
        """A workflow step with one inline command, or a run block for more."""
        head = "      - name: %s\n" % name
        if if_line:
            head += "        if: %s\n" % if_line
        if len(commands) == 1:
            return head + "        run: %s\n" % commands[0]
        return head + "        run: |\n" + "".join(
            "          %s\n" % command for command in commands)

    # The count step must carry its scope line; the others may leave it out.
    steps = {name: block(name, commands,
                         ALLOWED_IF if scope == SCOPE_REQUIRED else None)
             for name, commands, scope in REQUIRED_STEPS}
    triggers = (
        "name: tests\n"
        "\n"
        "on:\n"
        "  push:\n"
        "  pull_request:\n"
    )
    body = "      - name: Other\n        run: echo other\n" + "".join(steps.values())
    both = triggers + body

    def without(name: str) -> str:
        """The committed shape with one required step removed."""
        return both.replace(steps[name], "")

    # The controls that must pass: every step present, complete and fail-closed.
    accepts("the committed shape", both)
    accepts("the guard step on the Linux leg",
            both.replace(steps[GUARD_STEP_NAME],
                         block(GUARD_STEP_NAME, GUARD_COMMANDS, ALLOWED_IF)))
    accepts("the triggers written inline",
            "on: [push, pull_request]\n" + body)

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

    # Every required step, when it goes, is renamed, is switched off or is
    # allowed to fail.
    for name in steps:
        catches("a removed %s step" % name, without(name),
                "the %s step is missing" % name)
        catches("a renamed %s step" % name, both.replace(name, "Renamed"),
                "the %s step is missing" % name)
        # On the count step this leaves a second if: line; the guard reads a
        # false condition before it reads a scope.
        catches("a %s step disabled with if: false" % name,
                both.replace("      - name: %s\n" % name,
                             "      - name: %s\n        if: false\n" % name),
                "if: false")
        catches("a %s step with continue-on-error: true" % name,
                both.replace("      - name: %s\n" % name,
                             "      - name: %s\n"
                             "        continue-on-error: true\n" % name),
                "continue-on-error")

    # Weakenings that only the count step or the guard step can take.
    catches("a commented-out count command",
            both.replace("        run: " + COUNT_COMMANDS[0],
                         "        run: |\n          # " + COUNT_COMMANDS[0]),
            "exact command")
    catches("a count command that cannot fail",
            both.replace(COUNT_COMMANDS[0], COUNT_COMMANDS[0] + " || true"),
            "exact command")
    catches("a count step with no scope line",
            both.replace("        if: %s\n" % ALLOWED_IF, ""),
            "missing its if:")
    catches("a count step moved off the Linux leg",
            both.replace(ALLOWED_IF, "runner.os == 'Windows'"),
            "scoped by")
    catches("a count step without a run",
            both.replace("        run: %s\n" % COUNT_COMMANDS[0], ""),
            "no run")
    catches("a duplicated count step",
            both.replace(steps[COUNT_STEP_NAME], steps[COUNT_STEP_NAME] * 2),
            "the %s step appears more than once" % COUNT_STEP_NAME)

    catches("a commented-out guard command",
            both.replace("          " + GUARD_COMMANDS[0],
                         "          # " + GUARD_COMMANDS[0]),
            "exact command")
    catches("a guard step without a run",
            both.replace(steps[GUARD_STEP_NAME],
                         "      - name: %s\n        # no run\n" % GUARD_STEP_NAME),
            "no run")
    catches("a guard step moved off the Linux leg",
            both.replace(steps[GUARD_STEP_NAME],
                         block(GUARD_STEP_NAME, GUARD_COMMANDS,
                               "runner.os == 'Windows'")),
            "scoped by")
    catches("a guard name line removed, leaving its body behind",
            both.replace("      - name: %s\n" % GUARD_STEP_NAME, ""),
            "the %s step is missing" % GUARD_STEP_NAME)
    catches("a duplicated guard step",
            both.replace(steps[GUARD_STEP_NAME], steps[GUARD_STEP_NAME] * 2),
            "the %s step appears more than once" % GUARD_STEP_NAME)

    # The install step and the suite step are what the count is a count of.
    catches("an install step that no longer installs the package",
            both.replace(INSTALL_COMMANDS[1], "python -m pip install ."),
            "exact command")
    catches("a suite step that no longer runs pytest",
            both.replace(SUITE_COMMANDS[0],
                         "python -m benchmarks.test_count --check"),
            "exact command")
    catches("a suite command that cannot fail",
            both.replace(SUITE_COMMANDS[0], SUITE_COMMANDS[0] + " || true"),
            "exact command")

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
    print("test count CI guard: pass; every required step present and "
          "fail-closed, triggers on push and pull_request")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
