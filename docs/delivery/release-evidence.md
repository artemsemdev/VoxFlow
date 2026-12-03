# Store release evidence report

The [reconciler](../../scripts/release_evidence.py) combines an approved
[scope and candidate](store-release-scope.md), the pinned
[product catalog](../product/catalog.json), the
[permission traceability map](../testing/traceability/permission-journeys.json) and
reviewed test and manual records. It compares planned and integrated changes by
change ID, feature, kind and issue. Each scenario selected by the scope uses the
mandatory checks, minimum run counts and proof types defined in the map.

The version 1 [synthetic evidence input](../../scripts/tests/fixtures/release_evidence/evidence.json)
shows the input shape. Use one reviewed aggregate record per check. Bind each to
the same scenario, edition, bundle ID, version, build, source SHA, candidate ID,
signed artifact digest and requirement revision. Include a count, status,
reviewer and proof references. Missing, stale, failed, blocked or skipped
mandatory evidence produces `HOLD`. A duplicate check ID invalidates the input,
including a passing record following a failure. A reviewed optional exception
needs an owner, rationale, reference and expiry. It cannot waive a mandatory check.

The evidence owner review is bound to the exact artifact and requirement revision.
The best machine result is `READY_FOR_HUMAN_REVIEW`. The report shows a separate
release decision if the candidate manifest contains one. For the M1 handoff,
[#287](https://github.com/artemsemdev/VoxFlow/issues/287) owns report-only CI,
[#295](https://github.com/artemsemdev/VoxFlow/issues/295) owns verified candidate
provenance and [#300](https://github.com/artemsemdev/VoxFlow/issues/300) owns the
release decision. Keep raw logs, recordings, transcripts and credential-bearing
URLs private. Link redacted proofs from the input. The report validates their
presence and binding. The evidence owner verifies their contents.

## Reproduce the synthetic A02 pilot

Run from the repository root with Python 3.9 or later and Git history containing
the catalog revision pinned in the scope. A shallow checkout can use
`git fetch --unshallow origin` to obtain that revision.

```bash
fixtures=scripts/tests/fixtures/release_evidence
report_dir=$(mktemp -d)

report() {
  python3 scripts/release_evidence.py \
    --catalog docs/product/catalog.json \
    --mapping docs/testing/traceability/permission-journeys.json \
    --scope "$fixtures/scope.json" --candidate "$fixtures/candidate.json" \
    --evidence "$1" --json-out "$report_dir/$2.json" --markdown-out "$report_dir/$2.md"
}

report "$fixtures/evidence.json" ready
python3 - "$fixtures/evidence.json" "$report_dir/evidence-without-export.json" <<'PY'
import json
from pathlib import Path
import sys

source, dest = map(Path, sys.argv[1:])
fixture = json.loads(source.read_text())
export = next(row for row in fixture["records"] if row["check_id"] == "A02-STORE-EXPORT")
del export["proof"]["export"]
dest.write_text(json.dumps(fixture))
PY
report "$report_dir/evidence-without-export.json" hold || test "$?" -eq 1
python3 -m unittest discover -s scripts/tests -p test_release_evidence.py -v
```

| Redacted Markdown excerpt | Synthetic input | Exit |
| --- | --- | --- |
| **READY FOR HUMAN REVIEW** | A02 UI and relaunch, signed permission prompt and timeline, and export with a digest. | 0 |
| **HOLD** — `A02-STORE-EXPORT: missing proof: export` | Same candidate and evidence owner review. The export reference was removed. | 1 |

The complete fixture and all mutation tests use invented builds and
`example.invalid` links. For a real candidate, supply the observed records from
the signed build and its review packet.
