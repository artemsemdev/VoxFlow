import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
COVERAGE = REPO / "docs/testing/coverage"
sys.path.insert(0, str(COVERAGE))
from derive import desktop_skips, enforce_test_policy, test_counts


def case(name, result="Passed", *arguments):
    return {"nodeType": "Test Case", "nodeIdentifierURL": "test://com.apple.xcode/" + name,
            "result": result, "children": list(arguments)}


def summary(*, passed=0, failed=0, skipped=0, expected_failures=0, warnings=None):
    return {"passedTests": passed, "failedTests": failed, "skippedTests": skipped,
            "expectedFailures": expected_failures, "runtimeWarnings": warnings or [],
            "totalTestCount": passed + failed + skipped + expected_failures}


class CoverageGateTests(unittest.TestCase):
    def test_allowed_desktop_skip_and_passing_store_run(self):
        skip = "VoxFlow/VoxFlowTests/ChromiumInsertionIntegrationTests/finalTextPersists()"
        self.assertIn(skip, desktop_skips())
        enforce_test_policy({"testNodes": [case("desktop"), case(skip, "Skipped")]},
                            summary(passed=1, skipped=1), desktop_skips())
        legacy = summary(passed=1)
        legacy.pop("runtimeWarnings")
        enforce_test_policy({"testNodes": [case("store")]}, legacy, set())

    def test_zero_tests_does_not_pass(self):
        with self.assertRaisesRegex(ValueError, "No passing test cases"):
            enforce_test_policy({"testNodes": []}, summary(), set())

    def test_unexpected_skip_and_failure_do_not_pass(self):
        for result, counts in (("Skipped", summary(passed=1, skipped=1)),
                               ("Failed", summary(passed=1, failed=1)),
                               ("Expected Failure", summary(passed=1, expected_failures=1))):
            with self.subTest(result=result), self.assertRaisesRegex(ValueError, result + " case"):
                enforce_test_policy({"testNodes": [case("smoke"), case("regression", result)]}, counts, set())

    def test_passing_parent_does_not_mask_failed_or_duplicate_invocations(self):
        argument_id = "test://com.apple.xcode/smoke?args=1"
        good = {"nodeType": "Arguments", "nodeIdentifierURL": argument_id, "result": "Passed"}
        bad = {**good, "result": "Failed"}
        for arguments, reason in (((bad,), "Failed invocation"), ((bad, good), "Duplicate invocation IDs")):
            with self.subTest(arguments=arguments), self.assertRaisesRegex(ValueError, reason):
                enforce_test_policy({"testNodes": [case("smoke", "Passed", *arguments)]}, summary(passed=1), set())

    def test_passing_repetition_does_not_mask_the_first_failed_repetition(self):
        identifier = "test://com.apple.xcode/smoke"
        first = {"nodeType": "Repetition", "nodeIdentifierURL": identifier + "?i=1", "result": "Failed"}
        second = {"nodeType": "Repetition", "nodeIdentifierURL": identifier + "?i=2", "result": "Passed"}
        with self.assertRaisesRegex(ValueError, r"Failed invocation of smoke \(i=1\)"):
            enforce_test_policy({"testNodes": [case("smoke", "Passed", first, second)]}, summary(passed=1), set())

    def test_passing_repetition_cannot_mask_a_failed_nested_argument(self):
        identifier = "test://com.apple.xcode/smoke"
        argument = {"nodeType": "Arguments", "nodeIdentifierURL": identifier + "?args=synthetic&i=1",
                    "result": "Failed"}
        repetition = {"nodeType": "Repetition", "nodeIdentifierURL": identifier + "?i=1", "result": "Passed",
                      "children": [argument]}
        with self.assertRaisesRegex(ValueError, "Failed invocation of smoke"):
            enforce_test_policy({"testNodes": [case("smoke", "Passed", repetition)]}, summary(passed=1), set())

    def test_existing_derivation_rejects_repeated_case_ids(self):
        with self.assertRaisesRegex(ValueError, "Duplicate case IDs"):
            test_counts({"testNodes": [case("smoke", "Failed"), case("smoke")]}, summary(passed=1, failed=1))

    def test_runtime_warning_fails_without_exposing_its_message(self):
        with self.assertRaisesRegex(ValueError, "1 structured runtime warning") as failure:
            enforce_test_policy({"testNodes": [case("smoke")]},
                                summary(passed=1, warnings=[{"message": "private synthetic diagnostic"}]), set())
        self.assertNotIn("private synthetic diagnostic", str(failure.exception))

    def test_missing_export_fails_the_cli_before_creating_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            coverage = directory / "coverage.json"
            tests = directory / "tests.json"
            counts = directory / "summary.json"
            lines = directory / "out.tsv"
            totals = directory / "out.json"
            coverage.write_text(json.dumps({"targets": []}), encoding="utf-8")
            tests.write_text(json.dumps({"testNodes": [case("smoke")]}), encoding="utf-8")
            result = subprocess.run([sys.executable, COVERAGE / "derive.py", "--revision", "HEAD",
                                     "--source-root", str(REPO), "--coverage", coverage, "--tests", tests,
                                     "--summary", counts, "--lines-out", lines, "--totals-out", totals,
                                     "--enforce-test-policy", "store"], cwd=REPO, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("summary.json", result.stderr)
            self.assertFalse(lines.exists())
            self.assertFalse(totals.exists())
