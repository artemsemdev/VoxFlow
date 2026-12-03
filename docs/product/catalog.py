"""Validate the product catalog and generate its Markdown edition matrix."""
import argparse
from functools import cache
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPO = "https://github.com/artemsemdev/VoxFlow"
EDITIONS = {"store", "desktop"}
GRANTS = {"microphone", "accessibility", "contacts", "notifications", "fileRead", "fileWrite", "loginItem"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(*args):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True)
    return result.stdout


@cache
def source_paths(revision):
    require(re.fullmatch(r"[a-f0-9]{40}", revision), f"Invalid source revision {revision!r}")
    git("rev-parse", "--verify", f"{revision}^{{commit}}")
    return set(git("ls-tree", "-r", "--name-only", "-z", revision).split("\0")) - {""}


def validate(catalog, baseline=None):
    require(catalog["schema_version"] == 1, "Unsupported catalog schema")
    revision = catalog["source_revision"]
    paths = source_paths(revision)
    claims, builds = catalog["advertising"], catalog["builds"]
    require(not claims.keys() & builds.keys(), "Advertising and build references must have distinct keys")
    for key, claim in claims.items():
        require(claim["edition"] in EDITIONS and claim["title"], f"{key}: invalid advertising reference")
        if "url" in claim:
            require(claim["url"].startswith("https://") and claim["checked"], f"{key}: invalid public source")
        else:
            require(claim["path"] in paths, f"{key}: advertising source missing at {revision}")
    for key, build in builds.items():
        require(build["edition"] in EDITIONS and build["version"] and build["build"] and build["title"],
                f"{key}: invalid build identity")
        require(build["path"] in paths, f"{key}: build evidence missing at {revision}")
        if build["revision"] is not None:
            source_paths(build["revision"])

    features = catalog["features"]
    by_id = {feature["id"]: feature for feature in features}
    require(len(by_id) == len(features), "Duplicate feature ID")
    for feature_id, feature in by_id.items():
        require(re.fullmatch(r"[A-Z]+-[0-9]{2,}", feature_id), f"{feature_id}: invalid feature ID")
        require(feature["status"] in {"active", "retired"}, f"{feature_id}: invalid status")
        require(feature["name"] and feature["outcome"] and feature["unknowns"], f"{feature_id}: missing content")
        issues = feature["issues"]
        require(issues and all(type(issue) is int and issue > 0 for issue in issues),
                f"{feature_id}: invalid issue reference")
        if feature["status"] == "retired":
            require(feature.get("revision") and feature.get("retirement"), f"{feature_id}: missing retirement details")
        evidence_paths = source_paths(feature.get("revision", revision))
        require(feature["source"] and set(feature["source"]) <= evidence_paths,
                f"{feature_id}: source evidence path missing at its revision")
        for dependency in feature["dependencies"]:
            require(dependency != feature_id and dependency in by_id, f"{feature_id}: invalid dependency {dependency}")
            require(feature["status"] == "retired" or by_id[dependency]["status"] == "active",
                    f"{feature_id}: active dependency {dependency} is retired")
        require(set(feature["editions"]) == EDITIONS, f"{feature_id}: expected store and desktop")
        for edition, record in feature["editions"].items():
            require(record["source"] in {"present", "absent"} and record["scope"],
                    f"{feature_id}/{edition}: invalid source status or scope")
            for references, registry in ((record["advertised"], claims), (record["verified"], builds)):
                for key, detail in references.items():
                    require(key in registry and registry[key]["edition"] == edition and detail,
                            f"{feature_id}/{edition}: invalid evidence reference {key}")

        grants = feature["permissions"]
        require(set(grants) == {"required", "optional"}, f"{feature_id}: expected required and optional grants")
        for group in grants.values():
            for grant, rule in group.items():
                editions = rule["editions"]
                require(grant in GRANTS and editions and set(editions) <= EDITIONS and rule["when"],
                        f"{feature_id}: invalid permission rule {grant}")
                require(grant != "accessibility" or "store" not in editions,
                        f"{feature_id}: Store cannot require or request Desktop Accessibility")
        for grant in grants["required"].keys() & grants["optional"].keys():
            required = set(grants["required"][grant]["editions"])
            require(not required.intersection(grants["optional"][grant]["editions"]),
                    f"{feature_id}: {grant} is both required and optional in one edition")

    if baseline:
        for previous in baseline["features"]:
            feature_id = previous["id"]
            require(feature_id in by_id, f"{feature_id}: retain the existing ID")
            require(previous["status"] != "retired" or by_id[feature_id]["status"] == "retired",
                    f"{feature_id}: retired ID cannot be reactivated")


def markdown(catalog):
    revision = catalog["source_revision"]
    lines = [
        "# VoxFlow edition matrix", "",
        "Generated from [catalog.json](catalog.json). See [the catalog guide](README.md) for evidence and maintenance rules.",
        "", f"Source reviewed at [{revision[:12]}]({REPO}/commit/{revision}).",
        "Present and Absent describe source scope. Historical checks apply to the build linked in each row.",
        "", "| ID | User outcome | Store | Desktop |",
        "| --- | --- | --- | --- |",
    ]
    for feature in catalog["features"]:
        cells = [f'`{feature["id"]}`', feature["outcome"]]
        for edition in ("store", "desktop"):
            record = feature["editions"][edition]
            cell = f'{record["source"].capitalize()}. {record["scope"]}'
            if record["advertised"]:
                cell += " Claims " + ", ".join(f"[{key}]" for key in record["advertised"]) + "."
            if record["verified"]:
                cell += " Historical checks " + ", ".join(f"[{key}]" for key in record["verified"]) + "."
            cells.append("Retired" if feature["status"] == "retired" else cell)
        lines.append("| " + " | ".join(cell.replace("|", r"\|") for cell in cells) + " |")
    lines.append("")
    for key, entry in (catalog["advertising"] | catalog["builds"]).items():
        target = entry.get("url") or f'{REPO}/blob/{revision}/{entry["path"]}'
        lines.append(f'[{key}]: {target} "{entry["title"]}"')
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-matrix", action="store_true", help="Regenerate catalog.md after editing the JSON.")
    parser.add_argument("--baseline", metavar="REF", help="Compare IDs to an earlier revision containing a catalog.")
    args = parser.parse_args()
    try:
        catalog = json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))
        baseline = None
        if args.baseline:
            revision = git("rev-parse", "--verify", "--end-of-options", args.baseline + "^{commit}").strip()
            baseline = json.loads(git("show", f"{revision}:docs/product/catalog.json"))
        validate(catalog, baseline)
        expected = markdown(catalog)
        matrix = HERE / "catalog.md"
        if args.write_matrix:
            matrix.write_text(expected, encoding="utf-8")
        require(matrix.read_text(encoding="utf-8") == expected, "Edition matrix is stale. Use --write-matrix.")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Catalog validation failed: {error}\n")
    print(f'Validated {len(catalog["features"])} feature IDs, edition/permission rules, evidence and edition matrix.')


if __name__ == "__main__":
    main()
