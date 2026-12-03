# Permission journey traceability

[The machine-readable mapping](permission-journeys.json) covers [#304](https://github.com/artemsemdev/VoxFlow/issues/304).
It pins the feature catalog and [permission contract](../../product/permission-contract.md)
commits. A01–A05 describe Store launch/recovery journeys. D01 tracks Desktop-only clipboard
recovery separately.

Shared hosted tests provide component observations. Reports of passing host tests do not
establish results on a signed Store release. The [incident evidence](../../validation/279-store-first-launch.md)
supplies the documented historical component checks. The full coverage and skip inventory
remains tracked by [#281](https://github.com/artemsemdev/VoxFlow/issues/281).

Run from the repository root.

```sh
python3 -m unittest discover -s docs/testing/traceability -q
python3 docs/testing/traceability/validate_mapping.py
python3 docs/testing/traceability/validate_mapping.py --scenario A02
```

The report indexes checks by requirement ID and requirements by check ID. A mandatory check
records the minimum number of runs, required artifact types, edition and evidence lane.
Historical component passes never fulfill candidate checks. Gaps carry an issue, a device
environment and a reviewer role.

The generated [A02 report](a02-gaps.json) shows separate gaps for three consecutive UI runs,
the signed-system prompt and the resulting file/export digest. Regenerate it with
`validate_mapping.py --scenario A02` when the mapping changes. Hand the IDs and gap owners to
[#286](https://github.com/artemsemdev/VoxFlow/issues/286) for implementation and
[#306](https://github.com/artemsemdev/VoxFlow/issues/306) for the candidate report.
