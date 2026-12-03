#!/usr/bin/env python3
"""Reconcile a Store candidate for human review using redacted evidence records."""

import argparse
from datetime import date
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit


STORE_BUNDLE = "dev.artemsem.voxflow.store"
SHA = r"[0-9a-f]{40}"
DIGEST = r"[0-9a-f]{64}"
CHANGE_KINDS = {"added", "changed", "fixed", "removed", "disabled", "deferred"}
STATUSES = {"pass", "fail", "blocked", "skipped", "stale"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def named(value, label):
    require(isinstance(value, str) and value.strip() and value.isprintable(), f"Invalid {label}")
    return value


def pattern(value, regex, label):
    require(isinstance(value, str) and re.fullmatch(regex, value), f"Invalid {label}")
    return value


def reference(value, synthetic, label):
    named(value, label)
    url = urlsplit(value)
    require(url.scheme == "https" and url.hostname and not url.username and not url.password
            and not url.query and not any(char.isspace() or char in '<>[]' for char in value)
            and (synthetic or not url.hostname.endswith(".invalid")), f"Invalid {label}")
    return value


def indexed(rows, key, label):
    require(isinstance(rows, list), f"Invalid {label} list")
    result = {}
    for row in rows:
        identity = named(row[key], f"{label} {key}")
        require(identity not in result, f"Duplicate {label}: {identity}")
        result[identity] = row
    return result


def unique_json(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def read_input(path, kind=None):
    raw = path.read_bytes()
    try:
        data = json.loads(raw, object_pairs_hook=unique_json, parse_constant=invalid_constant)
    except ValueError as error:
        raise ValueError(f"{path.name}: {error}") from error
    require(isinstance(data, dict) and type(data.get("schema_version")) is int
            and data["schema_version"] == 1 and (kind is None or data.get("kind") == kind),
            f"Unsupported input schema: {path.name}")
    return data, raw


def verify_catalog(raw, revision):
    result = subprocess.run(
        ["git", "show", f"{revision}^{{commit}}:docs/product/catalog.json"],
        capture_output=True, check=False,
    )
    require(result.returncode == 0, "Pinned catalog revision is unavailable in the checkout")
    require(result.stdout == raw, "Catalog does not match the pinned revision")


def candidate_identity(scope, candidate, synthetic):
    require(scope["edition"] == candidate["edition"] == "store", "Expected Store edition")
    require(scope["scope_id"] == candidate["scope_id"], "Scope ID mismatch")
    require(candidate["bundle_id"] == STORE_BUNDLE, "Store bundle ID mismatch")
    require(scope["target_version"] == candidate["version"], "Candidate version differs from scope")
    pattern(candidate["version"], r"[0-9]+\.[0-9]+\.[0-9]+", "candidate version")
    pattern(candidate["build"], r"[0-9]+(?:\.[0-9]+)*", "candidate build")
    pattern(candidate["source_sha"], SHA, "candidate source SHA")
    named(candidate["candidate_id"], "candidate ID")
    named(candidate["app_store_connect_build_id"], "App Store Connect build ID")
    schemes, flags = candidate["schemes"], candidate["flags"]
    require(candidate["build_configuration"] == "Release"
            and isinstance(schemes, list) and "VoxFlowStore" in schemes
            and isinstance(flags, list) and "APP_STORE" in flags, "Invalid Store build settings")
    toolchain = candidate["toolchain"]
    for field in ("xcode", "sdk", "architecture"):
        named(toolchain[field], f"toolchain {field}")
    permissions = candidate["effective_permissions"]
    require(permissions["sandbox"] is True and permissions["accessibility"] is False
            and permissions["user_selected_files"] == "read-write"
            and permissions["app_scoped_bookmarks"] is True
            and permissions["microphone"] is True and permissions["contacts"] is True,
            "Incomplete or incompatible effective Store permissions")
    for field, key in (("dependencies", "name"), ("models", "id")):
        for record in indexed(candidate[field], key, field).values():
            named(record["revision"], f"{field} revision")
            named(record["integration" if field == "dependencies" else "delivery"], field)
    dsyms = indexed(candidate["dsyms"], "uuid", "dSYM")
    require(any(row["architecture"] == toolchain["architecture"] for row in dsyms.values()),
            "Missing dSYM for candidate architecture")
    for uuid, row in dsyms.items():
        pattern(uuid, r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}", "dSYM UUID")
        named(row["component"], "dSYM component")
    artifact = candidate["artifact"]
    named(artifact["name"], "artifact name")
    require(artifact["channel"] == "mac-app-store", "Invalid artifact channel")
    digest = pattern(artifact["sha256"], DIGEST, "signed artifact SHA-256")
    reference(artifact["evidence"], synthetic, "signed artifact evidence")
    previous = scope["previous_published"]
    require(previous["bundle_id"] == STORE_BUNDLE and previous["channel"] == "mac-app-store",
            "Invalid previous Store identity")
    named(previous["version"], "previous version")
    named(previous["build"], "previous build")
    if previous["source_sha"] is not None:
        pattern(previous["source_sha"], SHA, "previous Store source SHA")
    reference(previous["evidence"], synthetic, "previous Store evidence")
    return {key: candidate[key] for key in
            ("candidate_id", "edition", "bundle_id", "version", "build", "source_sha")} | {
                "artifact_sha256": digest,
            }


def compare_scope(scope, candidate, catalog):
    require(scope["inventory_policy"] == "inherit-active-edition-inventory", "Unknown inventory policy")
    features = indexed(catalog["features"], "id", "catalog feature")
    planned = indexed(scope["changes"], "id", "planned change")
    actual = indexed(candidate["changes"], "id", "candidate change")
    for row in (*planned.values(), *actual.values()):
        feature = features.get(row["feature_id"], {})
        require("store" in feature.get("editions", {}), f"Unknown Store feature: {row['feature_id']}")
        require(row["kind"] in CHANGE_KINDS and type(row["issue"]) is int and row["issue"] > 0,
                f"Invalid change: {row['id']}")
    active = {key: row for key, row in planned.items() if row["kind"] != "deferred"}
    fields = ("feature_id", "kind", "issue")
    issues, commits = candidate["pull_requests"], candidate["direct_commits"]
    require(isinstance(issues, list) and all(type(pr) is int and pr > 0 for pr in issues)
            and isinstance(commits, list), "Invalid candidate PR or direct commit inventory")
    for sha in commits:
        pattern(sha, SHA, "direct commit")
    unverified = []
    actual_prs, actual_commits = set(), set()
    for change_id, row in actual.items():
        prs, shas = row["pull_requests"], row["commits"]
        require(isinstance(prs, list) and isinstance(shas, list)
                and isinstance(row["affected_editions"], list), f"Invalid candidate change: {change_id}")
        require(all(type(pr) is int and pr in issues for pr in prs), f"Unlisted PR on {change_id}")
        for sha in shas:
            pattern(sha, SHA, "change commit")
        actual_prs.update(prs)
        actual_commits.update(shas)
        if row["identity_verified"] is not True or not shas or "store" not in row["affected_editions"]:
            unverified.append(change_id)
    return active, {
        "missing": sorted(active.keys() - actual.keys()),
        "unplanned": sorted(actual.keys() - active.keys()),
        "mismatched": sorted(key for key in active.keys() & actual.keys()
                             if any(active[key][field] != actual[key][field] for field in fields)),
        "unverified": sorted(unverified),
        "unreconciled_pull_requests": sorted(set(issues) - actual_prs),
        "unreconciled_direct_commits": sorted(set(commits) - actual_commits),
        "deferred": sorted(planned.keys() - active.keys()),
    }, [{"id": key, "name": features[key]["name"]} for key in
        sorted({row["feature_id"] for row in (*active.values(), *actual.values())})]


def expected_checks(active, mapping):
    scenarios = indexed(mapping["scenarios"], "id", "mapped scenario")
    checks, selected = {}, set()
    for change in active.values():
        scenario_ids = change["acceptance"]
        require(isinstance(scenario_ids, list), f"Invalid acceptance list: {change['id']}")
        for scenario_id in scenario_ids:
            scenario = scenarios.get(scenario_id)
            require(scenario and scenario["edition"] == "store"
                    and change["feature_id"] in scenario["features"],
                    f"Unmapped Store acceptance: {change['id']} / {scenario_id}")
            selected.add(scenario_id)
    require(selected, "Scope selects no evidence scenarios")
    for scenario_id in sorted(selected):
        rows = indexed(scenarios[scenario_id]["checks"], "id", "mapped check")
        require(any(row["mandatory"] is True for row in rows.values()),
                f"Scenario has no mandatory checks: {scenario_id}")
        for key, row in rows.items():
            require(key not in checks and type(row["mandatory"]) is bool
                    and type(row["minimum_runs"]) is int and row["minimum_runs"] > 0
                    and row["edition"] in {"store", "shared"}
                    and (not row["mandatory"] or row["edition"] == "store")
                    and isinstance(row["required_artifacts"], list),
                    f"Invalid mapped check: {key}")
            checks[key] = {"scenario": scenario_id, **row}
    return sorted(selected), checks


def review(record, identity, revision, synthetic, status):
    require(isinstance(record, dict) and record.get("status") == status, "Missing evidence owner review")
    for field, expected in (identity | {"requirement_revision": revision}).items():
        require(record.get(field) == expected, f"Owner review {field} mismatch")
    return {
        "owner": named(record["owner"], "evidence owner"),
        "reference": reference(record["reference"], synthetic, "owner review reference"),
    }


def check_records(evidence, identity, revision, checks, result):
    blockers, synthetic = result["blockers"], result["synthetic"]
    records = indexed(evidence["records"], "check_id", "evidence check")
    result["executed_checks"] = sorted(records)
    result["executed_scenarios"] = sorted(
        {named(row["scenario_id"], "executed scenario") for row in records.values()}
    )
    exceptions = indexed(evidence["exceptions"], "check_id", "reviewed exception")
    for key, row in exceptions.items():
        require(key in checks and not checks[key]["mandatory"], f"Exception cannot waive check: {key}")
        expiry = named(row["expires"], f"{key} exception date")
        require(date.fromisoformat(expiry) >= date.today(), f"Expired exception: {key}")
        result["reviewed_exceptions"].append({
            "check_id": key,
            "owner": named(row["owner"], f"{key} exception owner"),
            "reason": named(row["reason"], f"{key} exception reason"),
            "reference": reference(row["reference"], synthetic, f"{key} exception reference"),
            "expires": expiry,
        })
    for key in sorted(records.keys() - checks.keys()):
        blockers.append(f"Unexpected executed check: {key}")
    for key, check in checks.items():
        if key not in records:
            if check["mandatory"]:
                blockers.append(f"Missing mandatory check: {key}")
            continue
        row = records[key]
        try:
            binding = identity | {"requirement_revision": revision, "scenario_id": check["scenario"]}
            for field, expected in binding.items():
                require(row.get(field) == expected, f"{key}: {field} mismatch")
            status = row["status"]
            require(status in STATUSES, f"{key}: invalid status")
            proof = row["proof"]
            require(isinstance(proof, dict), f"{key}: invalid proof")
            for artifact, value in proof.items():
                if artifact == "artifact-digest":
                    pattern(value, DIGEST, f"{key}: artifact digest")
                else:
                    reference(value, synthetic, f"{key}: {artifact} proof")
            result["evidence"].append({
                "check_id": key, "scenario_id": check["scenario"], "status": status,
                "reference": reference(row["reference"], synthetic, f"{key} evidence reference"),
                "reviewer": named(row["reviewer"], f"{key} reviewer"), "proof": proof,
                "run_count": row["run_count"],
            })
            if check["mandatory"]:
                require(status == "pass", f"{key}: {status}")
                require(type(row["run_count"]) is int and row["run_count"] >= check["minimum_runs"],
                        f"{key}: minimum run count not met")
                for artifact in check["required_artifacts"]:
                    require(artifact in proof, f"{key}: missing proof: {artifact}")
        except (ValueError, KeyError, TypeError) as error:
            blockers.append(str(error))


def reconcile(args, result):
    scope, _ = read_input(args.scope, "release-scope")
    candidate, _ = read_input(args.candidate, "release-candidate")
    mapping, _ = read_input(args.mapping, "permission-traceability")
    catalog, raw_catalog = read_input(args.catalog)
    evidence, _ = read_input(args.evidence, "release-evidence")
    synthetic = scope["synthetic"]
    require(type(synthetic) is bool and synthetic is candidate["synthetic"] is evidence["synthetic"],
            "Synthetic and real records cannot be combined")
    result["synthetic"] = synthetic
    catalog_revision = pattern(scope["catalog_revision"], SHA, "catalog revision")
    require(catalog_revision == candidate["catalog_revision"] == mapping["catalog_revision"],
            "Catalog revision mismatch")
    verify_catalog(raw_catalog, catalog_revision)
    revision = pattern(mapping["requirement_revision"], SHA, "requirement revision")
    require(evidence["requirement_revision"] == revision, "Evidence requirement revision mismatch")
    identity = candidate_identity(scope, candidate, synthetic)
    result.update(candidate={**identity, **{key: candidate[key] for key in (
        "toolchain", "schemes", "flags", "build_configuration", "effective_permissions",
        "app_store_connect_build_id", "artifact", "dsyms", "dependencies", "models",
        "pull_requests", "direct_commits",
    )}}, catalog_revision=catalog_revision, requirement_revision=revision, scope_id=scope["scope_id"])
    active, differences, features = compare_scope(scope, candidate, catalog)
    result.update(scope_differences=differences, affected_features=features)
    result["blockers"].extend(f"{category}: {', '.join(map(str, items))}"
                              for category, items in differences.items()
                              if items and category != "deferred")
    approval = scope["approval"]
    require(approval["status"] == "approved", "Missing scope approval")
    named(approval["owner"], "scope owner")
    result["scope_approval"] = reference(approval["reference"], synthetic, "scope approval reference")
    decision = candidate["review"]
    require(decision["status"] in {"pending", "approved", "rejected"}, "Invalid recorded release decision")
    if decision["status"] != "pending":
        require(decision["artifact_sha256"] == identity["artifact_sha256"],
                "Recorded release decision does not match this artifact")
        named(decision["owner"], "release decision owner")
    result["recorded_release_decision"] = {
        "status": named(decision["status"], "recorded release decision"),
        "reference": reference(decision["reference"], synthetic, "release decision reference")
        if decision["status"] != "pending" else None,
    }
    scenarios, checks = expected_checks(active, mapping)
    result.update(expected_scenarios=scenarios, expected_checks=sorted(checks),
                  mandatory_checks=sorted(key for key, check in checks.items() if check["mandatory"]))
    check_records(evidence, identity, revision, checks, result)
    result["owner_review"] = review(evidence.get("owner_review"), identity, revision, synthetic, "reviewed")


def markdown(result):
    classification = {True: "Synthetic fixture", False: "Candidate evidence", None: "Unclassified input"}
    lines = ["# Release evidence", "", f"**{result['result'].replace('_', ' ')}**",
             classification[result["synthetic"]], "", "Release approval is a separate human decision."]
    for heading, key in (("Blocking findings", "blockers"), ("Affected features", "affected_features"),
                         ("Scope differences", "scope_differences"), ("Candidate identity", "candidate"),
                         ("Evidence", "evidence"), ("Reviewed exceptions", "reviewed_exceptions")):
        values = result.get(key, [])
        lines += ["", f"## {heading}", ""]
        if not values:
            lines.append("None recorded.")
        elif key == "evidence":
            for entry in values:
                lines.append(f"- `{entry['check_id']}` | {entry['status']} | {entry['run_count']} run(s)"
                             f" | {entry['reviewer']} | <{entry['reference']}>")
                for name, value in entry["proof"].items():
                    lines.append(f"  - {name} | {value}")
        elif key == "reviewed_exceptions":
            for entry in values:
                lines.append(f"- `{entry['check_id']}` | {entry['owner']} | expires {entry['expires']}"
                             f" | {entry['reason']} | <{entry['reference']}>")
        elif key == "affected_features":
            lines.extend(f"- `{item['id']}` | {item['name']}" for item in values)
        elif isinstance(values, dict):
            lines.extend(f"- {name} | {json.dumps(value, ensure_ascii=False)}"
                         for name, value in values.items())
        else:
            lines.extend(f"- {value}" for value in values)
    for name in ("expected_scenarios", "executed_scenarios", "mandatory_checks", "owner_review",
                 "scope_approval", "recorded_release_decision"):
        if name in result:
            lines += ["", f"- {name.replace('_', ' ').capitalize()} | {json.dumps(result[name])}"]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("catalog", "scope", "candidate", "mapping", "evidence", "json-out", "markdown-out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    outputs = [args.json_out.resolve(), args.markdown_out.resolve()]
    inputs = [getattr(args, name).resolve() for name in ("catalog", "scope", "candidate", "mapping", "evidence")]
    if outputs[0] == outputs[1] or set(outputs) & set(inputs):
        parser.error("Output paths must be different from each other and from inputs")
    result = {"schema_version": 1, "synthetic": None, "release_approval": "separate-human-decision",
              "blockers": [], "evidence": [], "reviewed_exceptions": []}
    try:
        reconcile(args, result)
    except (OSError, ValueError, KeyError, TypeError) as error:
        result["blockers"].append(f"Input or evidence rejected: {error}")
    result["result"] = "HOLD" if result["blockers"] else "READY_FOR_HUMAN_REVIEW"
    args.json_out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    args.markdown_out.write_text(markdown(result), encoding="utf-8")
    print(result["result"])
    return 1 if result["blockers"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
