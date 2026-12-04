from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from store_ci import STORE_BUNDLE_ID, validate_configuration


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
