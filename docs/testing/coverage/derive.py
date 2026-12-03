#!/usr/bin/env python3
"""Derive repository-relative coverage and invocation counts from private Xcode exports."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path, PurePosixPath
import subprocess


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def walk(nodes):
    for node in nodes:
        yield node
        yield from walk(node.get("children", []))


def test_counts(tree, summary):
    cases = [node for node in walk(tree["testNodes"]) if node["nodeType"] == "Test Case"]
    identities = {node["nodeIdentifierURL"] for node in cases}
    if len(identities) != len(cases):
        raise ValueError("Duplicate case IDs. Derive the baseline from a single configuration.")
    elements = Counter(case["result"] for case in cases)
    for apple_key, status in (
        ("passedTests", "Passed"), ("failedTests", "Failed"), ("skippedTests", "Skipped"),
        ("expectedFailures", "Expected Failure"),
    ):
        if elements[status] != summary.get(apple_key, 0):
            raise ValueError(f"{status} count differs between the result tree and summary")
    if len(cases) != summary["totalTestCount"]:
        raise ValueError("Case count differs between the result tree and summary")
    invocations = Counter()
    arguments_count = 0
    parameterized_count = 0
    for case in cases:
        arguments = [node for node in case.get("children", []) if node["nodeType"] == "Arguments"]
        invocations.update(node["result"] for node in (arguments or [case]))
        arguments_count += len(arguments)
        parameterized_count += bool(arguments)
    return {
        "unique_cases": len(cases),
        "case_results": dict(elements),
        "parameterized_cases_with_arguments_reported": parameterized_count,
        "parameterized_invocations_reported": arguments_count,
        "result_entries_including_arguments": dict(invocations),
    }


def inventory(revision):
    paths = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", revision, "--", "VoxFlow", "VoxFlowKit/Sources"],
        text=True,
    ).splitlines()
    return {path for path in paths if PurePosixPath(path).suffix in {".swift", ".m", ".mm", ".c", ".cpp"}
            and not path.startswith("VoxFlowKit/Sources/VoxFlowTestSupport/")}


def module_for(path):
    parts = PurePosixPath(path).parts
    return parts[0] if parts[0] == "VoxFlow" else parts[2]


def coverage_rows(report, root, paths):
    by_path = defaultdict(list)
    for target in report["targets"]:
        for row in target.get("files", []):
            source = PurePosixPath(row["path"])
            if source.is_relative_to(root):
                relative = str(source.relative_to(root))
                if relative in paths:
                    by_path[relative].append((target["name"], row))
    for path in sorted(paths):
        entries = by_path[path]
        targets = ",".join(sorted({name for name, _ in entries})) or "-"
        if not entries:
            yield module_for(path), path, "unreported", "", "", 0, targets
            continue
        first = entries[0][1]
        if any(other != first for _, other in entries[1:]):
            yield module_for(path), path, "conflict", "", "", len(entries), targets
        else:
            yield (module_for(path), path, "reported", first["coveredLines"], first["executableLines"],
                   len(entries), targets)


def module_totals(rows):
    grouped = defaultdict(Counter)
    for module, _, state, covered, executable, mapping_count, _ in rows:
        counts = grouped[module]
        counts[state] += 1
        counts["duplicate_paths"] += mapping_count > 1
        if state == "reported":
            counts["covered_lines"] += covered
            counts["executable_lines"] += executable
    return {key: dict(counts) for key, counts in sorted(grouped.items())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--source-root", type=PurePosixPath, required=True)
    for name in ("coverage", "tests", "summary", "lines-out", "totals-out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    paths = inventory(args.revision)
    rows = list(coverage_rows(read_json(args.coverage), args.source_root, paths))
    if not any(row[2] == "reported" for row in rows):
        parser.error("No production coverage found for the recorded source root")
    totals = test_counts(read_json(args.tests), read_json(args.summary))
    totals.update(source_revision=args.revision, modules=module_totals(rows))
    with args.lines_out.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        writer.writerow(("module", "source", "status", "covered", "executable", "mapping_count",
                         "report_targets"))
        writer.writerows(rows)
    args.totals_out.write_text(json.dumps(totals, indent=2) + "\n", encoding="utf-8")
    return int(any(row[2] == "conflict" for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
