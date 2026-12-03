import copy
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "release_evidence"


class ReleaseEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The script-test CI checkout is shallow. Pin the same catalog in a private fixture repository.
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.repository = Path(scratch.name)
        cls.catalog = cls.repository / "docs/product/catalog.json"
        cls.catalog.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "docs/product/catalog.json", cls.catalog)
        for args in (["init", "-q", "--template="], ["add", "docs/product/catalog.json"],
                     ["-c", "commit.gpgsign=false", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                      "commit", "-qm", "Pin synthetic test catalog"]):
            subprocess.run(["git", *args], cwd=cls.repository, check=True, capture_output=True)
        cls.revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=cls.repository, text=True
        ).strip()
        cls.mapping = cls.repository / "mapping.json"
        mapping = json.loads((ROOT / "docs/testing/traceability/permission-journeys.json").read_text())
        mapping["catalog_revision"] = cls.revision
        cls.mapping.write_text(json.dumps(mapping), encoding="utf-8")

    def setUp(self):
        self.inputs = {
            name: json.loads((FIXTURES / f"{name}.json").read_text())
            for name in ("scope", "candidate", "evidence")
        }
        self.records = self.inputs["evidence"]["records"]
        self.missing = set()
        for name in ("scope", "candidate"):
            self.inputs[name]["catalog_revision"] = self.revision

    def run_report(self, expected_status, finding=None):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory)
            command = [
                sys.executable, str(ROOT / "scripts/release_evidence.py"),
                "--catalog", str(self.catalog), "--mapping", str(self.mapping),
                "--json-out", str(dest / "report.json"), "--markdown-out", str(dest / "report.md"),
            ]
            for name, value in self.inputs.items():
                path = dest / f"{name}.json"
                if name not in self.missing:
                    path.write_text(json.dumps(value), encoding="utf-8")
                command.extend((f"--{name}", str(path)))
            completed = subprocess.run(command, cwd=self.repository, capture_output=True, text=True)
            self.assertEqual(completed.returncode, 1 if expected_status == "HOLD" else 0,
                             completed.stdout + completed.stderr)
            report = json.loads((dest / "report.json").read_text())
            markdown = (dest / "report.md").read_text()
            self.assertEqual(report["result"], expected_status)
            self.assertIn(f"**{expected_status.replace('_', ' ')}**", markdown)
            if finding:
                self.assertIn(finding, "\n".join(report["blockers"]))
            return report, markdown

    def test_synthetic_a02_ready_for_human_review(self):
        report, markdown = self.run_report("READY_FOR_HUMAN_REVIEW")
        self.assertTrue(report["synthetic"])
        self.assertEqual(report["expected_scenarios"], ["A02"])
        self.assertEqual(report["executed_scenarios"], ["A02"])
        self.assertEqual(report["mandatory_checks"], report["executed_checks"])
        self.assertEqual(report["release_approval"], "separate-human-decision")
        self.assertEqual(report["recorded_release_decision"]["status"], "pending")
        self.assertEqual(report["affected_features"], [{"id": "PERM-01", "name": "Permissions"}])
        self.assertEqual(report["reviewed_exceptions"][0]["check_id"], "A02-PERMISSION-COMPONENT")
        self.assertIn("https://example.invalid/synthetic/export", markdown)

    def test_missing_export_proof(self):
        del self.records[2]["proof"]["export"]
        self.run_report("HOLD", "A02-STORE-EXPORT: missing proof: export")

    def test_wrong_bundle_or_edition(self):
        for field, value, finding in [
            ("bundle_id", "dev.artemsem.voxflow", "Store bundle ID mismatch"),
            ("edition", "desktop", "Expected Store edition"),
        ]:
            with self.subTest(field=field):
                original = self.inputs["candidate"][field]
                self.inputs["candidate"][field] = value
                self.run_report("HOLD", finding)
                self.inputs["candidate"][field] = original

    def test_wrong_evidence_identity(self):
        for field, value in [
            ("build", "899"), ("source_sha", "2" * 40), ("edition", "desktop"),
            ("bundle_id", "dev.artemsem.voxflow"), ("artifact_sha256", "d" * 64),
            ("requirement_revision", "e" * 40), ("scenario_id", "A01"),
        ]:
            with self.subTest(field=field):
                original = self.records[2][field]
                self.records[2][field] = value
                self.run_report("HOLD", f"{field} mismatch")
                self.records[2][field] = original

    def test_changed_requirement_revision(self):
        self.inputs["evidence"]["requirement_revision"] = "2" * 40
        self.run_report("HOLD", "Evidence requirement revision mismatch")

    def test_unplanned_change(self):
        extra = copy.deepcopy(self.inputs["candidate"]["changes"][0])
        extra.update(id="UNPLANNED-EXAMPLE", feature_id="PREF-01")
        self.inputs["candidate"]["changes"].append(extra)
        report, _ = self.run_report("HOLD", "unplanned: UNPLANNED-EXAMPLE")
        self.assertEqual(report["scope_differences"]["unplanned"], ["UNPLANNED-EXAMPLE"])

    def test_missing_planned_change(self):
        self.inputs["candidate"]["changes"].clear()
        self.run_report("HOLD", "missing: STORE-FILE-ACCESS")

    def test_missing_mandatory_evidence(self):
        self.records.pop()
        self.run_report("HOLD", "Missing mandatory check: A02-STORE-EXPORT")

    def test_owner_review_required_and_bound_to_artifact(self):
        owner = self.inputs["evidence"].pop("owner_review")
        self.run_report("HOLD", "Missing evidence owner review")
        owner["artifact_sha256"] = "d" * 64
        self.inputs["evidence"]["owner_review"] = owner
        self.run_report("HOLD", "Owner review artifact_sha256 mismatch")

    def test_rejects_all_non_passing_mandatory_results(self):
        for status in ("fail", "blocked", "skipped", "stale"):
            with self.subTest(status=status):
                self.records[2]["status"] = status
                self.run_report("HOLD", f"A02-STORE-EXPORT: {status}")

    def test_earlier_failure_cannot_be_masked_by_duplicate_pass(self):
        earlier = copy.deepcopy(self.records[2])
        earlier["status"] = "fail"
        self.records.insert(0, earlier)
        self.run_report("HOLD", "Duplicate evidence check: A02-STORE-EXPORT")

    def test_insufficient_runs(self):
        self.records[0]["run_count"] = 2
        self.run_report("HOLD", "A02-STORE-UI: minimum run count not met")

    def test_mandatory_exception_cannot_waive_result(self):
        self.inputs["evidence"]["exceptions"][0]["check_id"] = "A02-STORE-EXPORT"
        self.run_report("HOLD", "Exception cannot waive check: A02-STORE-EXPORT")

    def test_unexpected_record_cannot_replace_expected_check(self):
        self.records[2]["check_id"] = "A01-STORE-UI"
        report, _ = self.run_report("HOLD", "Unexpected executed check: A01-STORE-UI")
        self.assertIn("Missing mandatory check: A02-STORE-EXPORT", report["blockers"])

    def test_missing_and_invalid_input(self):
        self.missing.add("evidence")
        self.run_report("HOLD", "Input or evidence rejected:")
        self.missing.clear()
        self.inputs["evidence"] = {"schema_version": 2}
        self.run_report("HOLD", "Unsupported input schema: evidence.json")
        self.inputs["evidence"]["invalid"] = float("nan")
        self.run_report("HOLD", "Invalid JSON constant: NaN")

    def test_bad_catalog_at_known_revision(self):
        with tempfile.TemporaryDirectory() as directory:
            self.catalog = Path(directory) / "catalog.json"
            self.catalog.write_text('{"schema_version": 1}')
            self.run_report("HOLD", "Catalog does not match the pinned revision")

    def test_mixed_synthetic_and_real_inputs(self):
        self.inputs["evidence"]["synthetic"] = False
        self.run_report("HOLD", "Synthetic and real records cannot be combined")


if __name__ == "__main__":
    unittest.main()
