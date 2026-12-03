# Product catalog

Use the [edition matrix](catalog.md) to browse feature IDs and compare Store with Desktop.
Use [catalog.json](catalog.json) for the source revision, grants, dependencies, references and open questions.
The matrix is generated from the JSON.
The [permission contract](permission-contract.md) specifies expected behavior for onboarding and grants.

## Evidence

- `source_revision` pins the reviewed source for every row unless the row records its own `revision`.
  Source status describes whether the path exists in that edition at that revision.
- `advertised` records the claim and where it appeared. The Store guide describes intended scope and
  candidate preparation. The public listing is a separate observation of the published description.
- `verified` records a specific historical check tied to an edition, version and build. An empty
  object means no build check is recorded for the row. A null build revision means the evidence
  record does not identify a source commit. The catalog records no new runtime certification.
- Grants apply to the action in `when`. File access and login-item registration are included alongside
  runtime consent. An empty grant group means the action has no direct grant of that kind.
  Dependencies point to related feature IDs. A compound feature can use a dependency for only one action.
  Keep uncertainty in `unknowns` and use repository issue numbers in `issues`.

## Architecture and review handoff

The macOS SwiftUI/AppKit shell assembles the shared SwiftPM modules in `AppServices`. Files and
dictation share a speech engine and model loader. The two XcodeGen specs select different bundle
IDs and compile-time paths, including Store's `APP_STORE` and sandbox entitlements. Both application
targets are macOS. [ADR index](../adr/README.md) · [Composition root](../../VoxFlow/App/AppServices.swift) · [Store target](../../app-store.yml) · [Desktop target](../../project.yml)

Store selects native editor insertion and local shortcut/snippet monitors. `requiresAccessibility`
is false, and the Store permission shim neither queries nor opens Accessibility. Desktop's global
capture and external insertion use Accessibility. Shared first-run onboarding still gates Continue
on Microphone, even though the Files queue uses a separate path. Use the reviewed revision in the
matrix and the `SETUP-01`, `PERM-01`, `FILE-01`, `VOICE-01` and `VOICE-02` records as inputs to the
permission contract. [Edition switch](../../VoxFlow/System/AppCapabilities.swift) · [Permission shim](../../VoxFlow/Dictation/Permissions.swift) · [Permission contract #280](https://github.com/artemsemdev/VoxFlow/issues/280)

Proposed follow-ups for independent product-owner and macOS QA review.

- Reconcile the live listing with the repository's pre-review status and match the actual Store
  bundle to its version, build and source revision. Verify HTTP and native stdio separately on an
  identified build and record which tools run. [Public listing](https://apps.apple.com/de/app/voxflow-offline-transcription/id6829487308?mt=12) · [Store guide](../app-store/README.md)
- Reproduce the first-run microphone gate with a clean Store install and synthetic audio. Use the
  edition contract to review a file-only route and recording opt-in. [First-launch investigation #279](https://github.com/artemsemdev/VoxFlow/issues/279) · [Permission contract #280](https://github.com/artemsemdev/VoxFlow/issues/280)
- Reconcile the two file cleanup claims after checking the short-file LLM path and fallback on the
  relevant builds. Clarify what the fixed zero request count in Privacy represents. [Desktop README](../../README.md) · [File cleanup implementation](../../VoxFlow/Files/ResultViewModel.swift) · [Privacy view](../../VoxFlow/Settings/PrivacySettingsView.swift)

## Adding or retiring a feature

Add a row with an unused `AREA-NN` ID, a user outcome, both edition records, grants, dependencies,
source paths, open questions and issue links. Cite only the checks documented for an identified
build. When advancing the shared source revision, recheck the active rows and their references.

Retire a feature by keeping its ID, last reviewed evidence and prior outcome. Mark it `retired`,
pin its last applicable source revision, record the reason and link the decision issue. Update
active rows that depended on it. Use a new ID for a different outcome.

Synthetic retirement example in `catalog.json` (the row's existing fields and issue links stay in place).

```diff
-    { "id": "DEMO-01", "status": "active", "name": "Sample preview",
+    { "id": "DEMO-01", "status": "retired", "name": "Sample preview",
+      "revision": "75f5baae20ddeca17c7d50c3883f71e9d9addddd",
+      "retirement": "The example workflow was removed.",
```

From the repository root, regenerate the matrix and check it.

```sh
python3 docs/product/catalog.py --write-matrix
python3 docs/product/catalog.py
git diff --check
```

After the catalog has landed, add `--baseline <base-ref>` to the validation command to check that
the change keeps previous IDs and never reactivates a retired ID. Git supplies pinned source paths
and the optional baseline. Issue numbers are checked for valid syntax locally, then resolved on GitHub in review.
