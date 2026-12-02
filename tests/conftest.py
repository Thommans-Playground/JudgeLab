"""Acceptance-criteria progress for the whole test suite.

Mark a test with the use-case acceptance criteria it verifies:

    @pytest.mark.acceptance("AC-001-01")
    def test_something(): ...

After every run, pytest prints every criterion defined in the use cases
(docs/usecases/UC-*/*.feature, one Gherkin Scenario per criterion, tagged
@AC-001-01), grouped by use case, with its status in that run. A failing
criterion also shows its Given/When/Then steps, to see which clause broke.

Run the tests of one criterion or one use case with:

    uv run pytest --ac AC-001-09
    uv run pytest --uc UC-001
"""

import re
from collections import defaultdict
from pathlib import Path

import pytest

USECASES_DIR = Path(__file__).resolve().parents[1] / "docs" / "usecases"
TAG = re.compile(r"@(AC-\d{3}-\d{2,})")
SCENARIO = re.compile(r"^\s*Scenario(?: Outline)?:\s*(.*)")
STEP = re.compile(r"^\s*(Given|When|Then|And|But)\b")
RESULTS = pytest.StashKey[dict]()
STATUS_ORDER = ("PASS", "FAIL", "skipped", "not tested")
STATUS_COLORS = {
    "PASS": {"green": True},
    "FAIL": {"red": True, "bold": True},
    "skipped": {"yellow": True},
    "not tested": {"light": True},
}


def pytest_addoption(parser):
    group = parser.getgroup("acceptance")
    group.addoption(
        "--ac",
        action="append",
        default=[],
        metavar="AC-001-09",
        help="run only the tests marked with this criterion",
    )
    group.addoption(
        "--uc",
        action="append",
        default=[],
        metavar="UC-001",
        help="run only the tests marked with a criterion of this use case",
    )


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "acceptance(*ids): use-case acceptance criteria verified by this test"
    )
    config.stash[RESULTS] = defaultdict(list)


def requested(config) -> tuple[list[str], tuple[str, ...]]:
    """The criteria (--ac) and the criterion-ID prefixes of the use cases (--uc) asked for."""
    wanted_ac = [value.upper() for value in config.getoption("--ac")]
    wanted_uc = [value.upper() for value in config.getoption("--uc")]
    return wanted_ac, tuple(f"AC-{uc.removeprefix('UC-')}-" for uc in wanted_uc)


def is_requested(criterion: str, config) -> bool:
    wanted_ac, prefixes = requested(config)
    if not (wanted_ac or prefixes):
        return True
    return criterion in wanted_ac or criterion.startswith(prefixes)


def pytest_collection_modifyitems(config, items):
    wanted_ac, prefixes = requested(config)
    if not (wanted_ac or prefixes):
        return
    known = {criterion for criteria in defined_criteria().values() for criterion in criteria}
    for criterion in wanted_ac:
        if criterion not in known:
            raise pytest.UsageError(f"--ac {criterion}: no such criterion in docs/usecases")
    for prefix in prefixes:
        if not any(criterion.startswith(prefix) for criterion in known):
            raise pytest.UsageError(f"--uc UC-{prefix[3:-1]}: no such use case in docs/usecases")

    def selected(item):
        marker = item.get_closest_marker("acceptance")
        ids = marker.args if marker else ()
        return any(is_requested(criterion, config) for criterion in ids)

    kept = [item for item in items if selected(item)]
    config.hook.pytest_deselected(items=[item for item in items if item not in kept])
    items[:] = kept


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    marker = item.get_closest_marker("acceptance")
    if marker and (report.when == "call" or report.outcome != "passed"):
        for criterion in marker.args:
            item.config.stash[RESULTS][criterion].append(report.outcome)
    return report


def defined_criteria() -> dict[str, dict[str, tuple[str, list[str]]]]:
    """{use case heading: {criterion id: (description, steps)}}, in use-case order.

    A criterion is an @AC-... tag; its description is the title of the
    Scenario that follows the tag, and its steps are that Scenario's
    Given/When/Then lines. Scenarios tagged @retired are left out.
    """
    usecases = {}
    for feature in sorted(USECASES_DIR.glob("UC-*/*.feature")):
        heading = feature.parent.name
        criteria = {}
        tagged, retired, steps = [], False, []
        for line in feature.read_text(encoding="utf-8").splitlines():
            if line.startswith("Feature:"):
                heading = line.removeprefix("Feature:").strip()
            elif line.lstrip().startswith("@"):
                tagged += TAG.findall(line)
                retired = retired or "@retired" in line.split()
            elif match := SCENARIO.match(line):
                steps = []
                if not retired:
                    for criterion in tagged:
                        criteria[criterion] = (match.group(1).strip(), steps)
                tagged, retired = [], False
            elif STEP.match(line):
                steps.append(line.strip())
        usecases[heading] = criteria
    return usecases


def status_of(outcomes: list[str]) -> str:
    if not outcomes:
        return "not tested"
    if "failed" in outcomes:
        return "FAIL"
    if all(outcome == "passed" for outcome in outcomes):
        return "PASS"
    return "skipped"


def pytest_terminal_summary(terminalreporter, config):
    results = config.stash[RESULTS]
    usecases = {
        heading: {c: d for c, d in criteria.items() if is_requested(c, config)}
        for heading, criteria in defined_criteria().items()
    }
    known = {criterion for criteria in usecases.values() for criterion in criteria}
    undefined = sorted(c for c in set(results) - known if is_requested(c, config))
    if not known and not undefined:
        return
    counts = defaultdict(int)
    write = terminalreporter.write

    def criterion_line(status, criterion, description):
        counts[status] += 1
        write("  ")
        write(f"{status:<11}", **STATUS_COLORS[status])
        write(f" {criterion}  {description}\n")

    terminalreporter.write_sep("=", "acceptance criteria")
    for heading, criteria in usecases.items():
        if not criteria:
            continue
        statuses = {criterion: status_of(results.get(criterion, [])) for criterion in criteria}
        passing = sum(status == "PASS" for status in statuses.values())
        write(heading, bold=True)
        write(f"  ({passing}/{len(criteria)} passing)\n")
        for criterion, (description, steps) in criteria.items():
            criterion_line(statuses[criterion], criterion, description[:60])
            if statuses[criterion] == "FAIL":
                for step in steps:
                    write(f"{'':15}{step}\n", red=True)
    for criterion in undefined:
        description = "(marked on a test but not defined in any use case)"
        criterion_line(status_of(results[criterion]), criterion, description)
    totals = [status for status in STATUS_ORDER if counts[status]]
    for i, status in enumerate(totals):
        write(f"{counts[status]} {status}", **STATUS_COLORS[status])
        write(" · " if i < len(totals) - 1 else "\n")
