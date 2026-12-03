import copy
import json
import unittest

from validate_mapping import CATALOG, CONTRACT, HERE, ROOT, report, revision, validate


class MappingTests(unittest.TestCase):
    def setUp(self):
        self.mapping = json.loads((HERE / "permission-journeys.json").read_text())
        self.catalog = json.loads((ROOT / CATALOG).read_text())
        self.contract = (ROOT / CONTRACT).read_text()

    def check(self, mapping):
        validate(mapping, self.catalog, self.contract, revision(CATALOG), revision(CONTRACT))

    def test_valid_mapping_keeps_a02_gaps_visible(self):
        self.check(self.mapping)
        a02 = report(self.mapping, "A02")
        self.assertIn("A02-STORE-EXPORT", {gap["id"] for gap in a02["gaps"]})
        self.assertIn("A02-STORE-UI", a02["requirements_to_checks"]["VF03-MIC-03"])
        self.assertEqual(a02["checks_to_requirements"]["A02-STORE-UI"]["scenario"], "A02")

    def test_unknown_feature(self):
        self.mapping["scenarios"][0]["features"].append("MISSING-01")
        with self.assertRaisesRegex(ValueError, "unknown feature"):
            self.check(self.mapping)

    def test_duplicate_scenario(self):
        self.mapping["scenarios"].append(copy.deepcopy(self.mapping["scenarios"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate scenario"):
            self.check(self.mapping)

    def test_stale_requirement_revision(self):
        self.mapping["requirement_revision"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "Stale requirement_revision"):
            self.check(self.mapping)

    def test_desktop_proof_cannot_substitute_for_store(self):
        self.mapping["scenarios"][1]["checks"][2]["edition"] = "desktop"
        with self.assertRaisesRegex(ValueError, "wrong evidence edition"):
            self.check(self.mapping)


if __name__ == "__main__":
    unittest.main()
