"""Validate the Store build and publish only aggregate Store test results."""

import argparse
import json
import os
from pathlib import Path
import plistlib
import subprocess

from check_build_logs import xcresult_warnings


STORE_BUNDLE_ID = "dev.artemsem.voxflow.store.ci"


def command(*args):
    return subprocess.check_output(args, stderr=subprocess.DEVNULL)


def validate_configuration(build_settings, bundle_id, expected_entitlements, signed_entitlements):
    flags = build_settings.get("SWIFT_ACTIVE_COMPILATION_CONDITIONS", "").split()
    if not {"APP_STORE", "VOXFLOW_STORE_TESTING"}.issubset(flags):
        raise ValueError("Store testing must compile with APP_STORE and VOXFLOW_STORE_TESTING")
    if build_settings.get("PRODUCT_BUNDLE_IDENTIFIER") != STORE_BUNDLE_ID or bundle_id != STORE_BUNDLE_ID:
        raise ValueError("Store testing must use the isolated bundle identifier")
    if expected_entitlements.get("com.apple.security.app-sandbox") is not True:
        raise ValueError("Store entitlement configuration must enable App Sandbox")
    if any(signed_entitlements.get(key) != value for key, value in expected_entitlements.items()):
        raise ValueError("Signed Store entitlements differ from the Store entitlement configuration")


def check_app(settings_path, app):
    entries = json.loads(settings_path.read_bytes())
    settings = next(entry["buildSettings"] for entry in entries if entry["target"] == "VoxFlowStore")
    expected = plistlib.loads(Path("StoreDistribution/VoxFlowStore.entitlements").read_bytes())
    info = plistlib.loads((app / "Contents/Info.plist").read_bytes())
    executable = app / "Contents/MacOS" / info["CFBundleExecutable"]
    if command("xcrun", "lipo", "-archs", executable).split() != [b"arm64"]:
        raise ValueError("The Store executable must be native arm64")
    command("codesign", "--verify", "--strict", app)
    signed = plistlib.loads(command("codesign", "-d", "--entitlements", "-", "--xml", app))
    validate_configuration(settings, info["CFBundleIdentifier"], expected, signed)


def summarize_tests(bundle, legacy_result):
    print("\n### Store · arm64\n")
    for label, variable in (("Build and warning scan", "STORE_BUILD"),
                            ("Edition and signed entitlements", "STORE_CONFIGURATION"),
                            ("UI test and warning scan", "STORE_TEST")):
        print(f"- {label}: {os.environ.get(variable, 'unreported')}")
    if not bundle.is_dir():
        print("- Test counts and line coverage: unavailable")
        return False

    report = json.loads(command("xcrun", "xcresulttool", "get", "test-results", "summary", "--path", bundle))
    passed, failed, skipped, expected_failures = (
        report[key] for key in ("passedTests", "failedTests", "skippedTests", "expectedFailures")
    )
    print(f"- UI tests: {passed} passed, {failed} failed, {skipped} skipped, {expected_failures} expected failures")
    warnings = xcresult_warnings(json.loads(legacy_result.read_bytes()))
    print(f"- Structured warnings: {len(warnings)}")
    coverage = json.loads(command("xcrun", "xccov", "view", "--report", "--only-targets", "--json", bundle))
    app_target = next((target for target in coverage if target["name"] == "VoxFlow.app"), None)
    if not app_target or not app_target["coveredLines"]:
        print("- Store app line coverage: unavailable")
        return False
    print(f"- Store app line coverage: {app_target['coveredLines']}/{app_target['executableLines']}")
    return passed > 0 and not (failed or skipped or expected_failures or warnings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="action", required=True)
    app = subcommands.add_parser("app")
    app.add_argument("settings", type=Path)
    app.add_argument("app", type=Path)
    summary = subcommands.add_parser("summary")
    summary.add_argument("bundle", type=Path)
    summary.add_argument("legacy_result", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "app":
            check_app(args.settings, args.app)
        elif not summarize_tests(args.bundle, args.legacy_result):
            parser.exit(1, "Store validation requires a passing, unskipped UI test with app coverage.\n")
    except (OSError, ValueError, KeyError, TypeError, StopIteration, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Unable to validate Store results ({error}).\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
