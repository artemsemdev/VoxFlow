# Desktop coverage baseline and Store evidence gaps

Measured for [#281](https://github.com/artemsemdev/VoxFlow/issues/281) from
`develop` at `96e505db1b1d95ca82e729c153b61bbe5ee65dbe`. This was a Desktop
Debug test host with production Swift sources, Xcode 27.2 (27B52) and macOS
27.0.1 (26A434) on arm64. Codex reviewed the Xcode exports and cross-checked
the counts and registered skips.

| Result | Unique cases | Passed cases | Parameterized invocations reported | Passed including argument invocations | Skipped | Failed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Desktop 2.1.2 (6), current baseline | 1,345 | 1,280 | 251 | 1,450 | 65 | 0 |
| Desktop 2.1.2 (7), historical hotfix | 1,334 | 1,269 | 251 | 1,439 | 65 | 0 |
| Store 2.1.1 (5) | Unknown | Unknown | Unknown | Unknown | Unknown | Unknown |

The [machine-readable baseline](baseline.json) records the source and fixture
revisions, schemes, build conditions, environment, Whisper, Qwen and Silero
assets and module counters. The current model hashes were measured locally.
The historical checkpoint records the model filenames from its logs. The
historical external model digests were not captured.

The [production line register](desktop-lines.tsv) counts **13,447 of 25,563**
reported executable lines across **234** source files. It lists every
tracked production implementation candidate under the app and package source
roots, excluding test code, test support, generated output, dependency
checkouts, and headers. For a production file that Xcode attributes to
multiple targets, all 59 duplicate mappings matched including the function
coverage records and each path was counted once. A disagreement is
reported as a conflict and excluded from totals. Use this command for the
**24 unreported** paths. Their executable counts and coverage are unknown.

```bash
awk -F '\t' '$3 == "unreported" {print $2}' docs/testing/coverage/desktop-lines.tsv
```

The [skip register](skip-register.tsv) reconciles all 65 historical and all 65
current skips by Xcode test ID. There are 64 in common, one historical-only
audio case and one current-only Store render case. The [lane register](skip-lanes.tsv)
gives the cause, owner, required lane and evidence deadline for each skip.
The [journey map](journeys.tsv) points to observed Desktop component, model and
storage results and the remaining system journeys. Store measurements stay
unknown because `app-store.yml` defines a build scheme without a Test action.
The hosted Store-like render and simulated grants are listed as component
checks. Signed Store UI and physical checks remain in the
[permission traceability map](../traceability/permission-journeys.json).

## Reproduce

From a clean checkout of the baseline revision, resolve the project's dependencies
and make the recorded models available. Leave interactive and hardware opt-ins
unset for the baseline run. Use a fresh private output directory.

```bash
scratch=$(mktemp -d)
xcodegen generate
xcodebuild -project VoxFlow.xcodeproj -xcconfig Build.xcconfig -scheme VoxFlow \
  -configuration Debug -destination 'platform=macOS,arch=arm64' \
  -enableCodeCoverage YES -resultBundlePath "$scratch/desktop.xcresult" test \
  > "$scratch/desktop.log" 2>&1
xcrun xccov view --report --json "$scratch/desktop.xcresult" > "$scratch/coverage.json"
xcrun xcresulttool get test-results tests --path "$scratch/desktop.xcresult" > "$scratch/tests.json"
xcrun xcresulttool get test-results summary --path "$scratch/desktop.xcresult" > "$scratch/summary.json"
xcrun xcresulttool get object --legacy --path "$scratch/desktop.xcresult" --format json > "$scratch/result.json"
python3 scripts/check_build_logs.py "$scratch/desktop.log" --xcresult-json "$scratch/result.json"
```

Run the following from the checkout that contains the baseline tool. Set
`baseline_checkout` to the checkout used to run Xcode and keep the same
`scratch` output directory.

```bash
python3 docs/testing/coverage/derive.py --revision "$(git -C "$baseline_checkout" rev-parse HEAD)" \
  --source-root "$baseline_checkout" --coverage "$scratch/coverage.json" \
  --tests "$scratch/tests.json" --summary "$scratch/summary.json" \
  --lines-out "$scratch/desktop-lines.tsv" --totals-out "$scratch/desktop-totals.json"
```

The test totals use each case's argument results when Xcode reports arguments.
A skipped case with no reported arguments remains a single skipped result entry.
Compare these aggregates and the per-path lines, and update the skip and journey
registers only from observed outcomes. Keep raw Xcode output private.

## Verify Xcode results before deriving coverage

Add `--enforce-test-policy desktop` to `derive.py` to reject empty, failed, skipped
or inconsistent results. Only Desktop skips in the baseline register are allowed.
Use `--enforce-test-policy store` for the Store result, which has no registered
skips. Both choices reject failed or duplicate repetitions and parameterized
invocations before writing coverage reports. The first failing invocation's ID
identifies the recorded attempt. Run `check_build_logs.py` as shown above to
verify build and test logs and structured warnings across Xcode versions.
