"""Validate the permission mapping and show required checks and gaps."""
import argparse
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CATALOG = "docs/product/catalog.json"
CONTRACT = "docs/product/permission-contract.md"
CORE = {"A01", "A02", "A03", "A04", "A05"}
LANES = {"hosted": "stubbed-component", "ui": "candidate-ui", "signed-device": "signed-physical"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def revision(path):
    completed = subprocess.run(
        ["git", "log", "-1", "--format=%H", "--", path], cwd=ROOT, check=True, capture_output=True, text=True,
    )
    return completed.stdout.strip()


def validate(mapping, catalog, contract, catalog_revision, requirement_revision):
    require(mapping["schema_version"] == 1 and mapping["kind"] == "permission-traceability", "Unsupported mapping")
    for field, expected in (("catalog_revision", catalog_revision), ("requirement_revision", requirement_revision)):
        require(re.fullmatch(r"[a-f0-9]{40}", expected) and mapping[field] == expected, f"Stale {field}")
    features = {row["id"]: row for row in catalog["features"]}
    requirements = set(re.findall(r"^\| \*\*(VF03-[A-Z]+-\d{2})\*\*", contract, re.MULTILINE))
    scenario_ids, check_ids = set(), set()
    for scene in mapping["scenarios"]:
        sid, edition = scene["id"], scene["edition"]
        require(sid not in scenario_ids, f"Duplicate scenario: {sid}")
        scenario_ids.add(sid)
        require(edition == ("store" if sid in CORE else "desktop" if re.fullmatch(r"D\d{2}", sid) else None),
                f"{sid}: invalid scenario edition")
        require(scene["features"] and scene["requirements"] and scene["checks"] and scene["issues"],
                f"{sid}: missing references or checks")
        require(scene["prerequisites"] and scene["expected"], f"{sid}: missing prerequisites or outcome")
        for feature in scene["features"]:
            require(feature in features and features[feature]["status"] == "active", f"{sid}: unknown feature {feature}")
            require(features[feature]["editions"][edition]["source"] == "present", f"{sid}: {feature} is outside edition")
        require(set(scene["requirements"]) <= requirements, f"{sid}: unknown permission requirement")
        require(all(type(i) is int and i > 0 for i in scene["issues"]), f"{sid}: invalid issue")
        require(any(check["mandatory"] for check in scene["checks"]), f"{sid}: missing mandatory coverage")
        for check in scene["checks"]:
            cid, lane = check["id"], check["lane"]
            require(cid.startswith(sid + "-") and cid not in check_ids, f"{sid}: invalid or duplicate check {cid}")
            check_ids.add(cid)
            require(check["edition"] in {edition, "shared"}, f"{cid}: wrong evidence edition")
            require(lane in LANES and check["evidence_type"] == LANES[lane], f"{cid}: invalid lane/evidence type")
            require(check["environment"] and check["reviewer"] and type(check["minimum_runs"]) is int
                    and check["minimum_runs"] > 0, f"{cid}: missing environment, reviewer or run count")
            if check["mandatory"]:
                require(lane != "hosted" and check["edition"] == edition and check["required_artifacts"],
                        f"{cid}: mandatory proof needs candidate-specific evidence")
            if check["status"] == "historical-pass":
                source = ROOT / (check["source_path"] or "")
                test = check["test_id"]
                require(lane == "hosted" and not check["mandatory"] and test and source.is_file() and check["evidence_ref"],
                        f"{cid}: incomplete historical evidence")
                require((ROOT / check["evidence_ref"].split("#")[0]).is_file(), f"{cid}: missing evidence record")
                function = test.rsplit("/", 1)[-1].removesuffix("()")
                require(re.search(rf"\bfunc\s+{re.escape(function)}\s*\(", source.read_text(encoding="utf-8")),
                        f"{cid}: test identifier does not resolve")
            else:
                require(check["status"] in {"gap", "blocked"} and type(check["gap_issue"]) is int
                        and check["gap_issue"] > 0 and not check["evidence_ref"], f"{cid}: missing or invalid gap")
    require(CORE <= scenario_ids, "A01–A05 are required")


def report(mapping, selection):
    forward, reverse, gaps = {}, {}, []
    for scene in mapping["scenarios"]:
        if selection and scene["id"] != selection:
            continue
        for check in scene["checks"]:
            cid = check["id"]
            reverse[cid] = {"scenario": scene["id"], "requirements": scene["requirements"]}
            for requirement in scene["requirements"]:
                forward.setdefault(requirement, []).append(cid)
            if check["status"] in {"gap", "blocked"}:
                gaps.append({key: check[key] for key in ("id", "status", "gap_issue", "lane",
                                                          "required_artifacts", "environment", "reviewer")})
    require(bool(reverse), f"Unknown scenario {selection}")
    return {"scenario": selection, "requirement_revision": mapping["requirement_revision"],
            "requirements_to_checks": forward, "checks_to_requirements": reverse, "gaps": gaps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", help="Limit the gap report to a named scenario.")
    args = parser.parse_args()
    try:
        mapping = json.loads((HERE / "permission-journeys.json").read_text(encoding="utf-8"))
        catalog = json.loads((ROOT / CATALOG).read_text(encoding="utf-8"))
        contract = (ROOT / CONTRACT).read_text(encoding="utf-8")
        validate(mapping, catalog, contract, revision(CATALOG), revision(CONTRACT))
        print(json.dumps(report(mapping, args.scenario), indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Invalid mapping: {error}\n")


if __name__ == "__main__":
    main()
