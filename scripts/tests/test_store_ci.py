from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from store_ci import STORE_BUNDLE_ID, summarize_tests, validate_configuration


class StoreConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.settings = {
            "PRODUCT_BUNDLE_IDENTIFIER": STORE_BUNDLE_ID,
            "SWIFT_ACTIVE_COMPILATION_CONDITIONS": "DEBUG APP_STORE VOXFLOW_STORE_TESTING",
        }
        self.entitlements = {"com.apple.security.app-sandbox": True, "com.apple.security.device.audio-input": True}

    def test_accepts_the_store_configuration(self):
        validate_configuration(self.settings, STORE_BUNDLE_ID, self.entitlements, self.entitlements)

    def test_rejects_missing_store_flag(self):
        self.settings["SWIFT_ACTIVE_COMPILATION_CONDITIONS"] = "DEBUG VOXFLOW_STORE_TESTING"
        with self.assertRaisesRegex(ValueError, "compile with APP_STORE"):
            validate_configuration(self.settings, STORE_BUNDLE_ID, self.entitlements, self.entitlements)

    def test_rejects_production_bundle_id(self):
        with self.assertRaisesRegex(ValueError, "isolated bundle identifier"):
            validate_configuration(self.settings, "dev.artemsem.voxflow.store", self.entitlements, self.entitlements)

    def test_rejects_omitted_signed_microphone_entitlement(self):
        with self.assertRaisesRegex(ValueError, "Signed Store entitlements differ"):
            validate_configuration(self.settings, STORE_BUNDLE_ID, self.entitlements,
                                   {"com.apple.security.app-sandbox": True})


class StoreSummaryTests(unittest.TestCase):
    def test_xcode_26_summary_without_runtime_warnings_uses_the_legacy_export(self):
        summary = {"passedTests": 1, "failedTests": 0, "skippedTests": 0, "expectedFailures": 0}
        coverage = [{"name": "VoxFlow.app", "coveredLines": 1, "executableLines": 2}]
        warning = {"message": {"_value": "synthetic private detail"}}
        for issues in ({}, {"testWarningSummaries": {"_values": [warning]}}):
            with self.subTest(issues=issues), tempfile.TemporaryDirectory() as directory:
                bundle = Path(directory)
                result = bundle / "result.json"
                result.write_text(json.dumps({"issues": issues}), encoding="utf-8")
                output = StringIO()
                responses = map(json.dumps, (summary, coverage))
                with patch("store_ci.command", side_effect=responses), redirect_stdout(output):
                    self.assertEqual(summarize_tests(bundle, result), not issues)
                self.assertIn(f"Structured warnings: {int(bool(issues))}", output.getvalue())
                self.assertNotIn(warning["message"]["_value"], output.getvalue())
