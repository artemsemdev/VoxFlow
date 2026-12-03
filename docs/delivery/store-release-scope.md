# Store release scope and candidate reconciliation

Use the version 1 [planned scope](../../releases/templates/scope.json) and
[actual candidate](../../releases/templates/candidate.json) for [#305](https://github.com/artemsemdev/VoxFlow/issues/305).
The templates complement the [release process](release-process.md). A milestone tracks execution.
A scope records what the product owner intends to ship for one edition and version.

## Planned scope

Record the edition, proposed marketing version, scope ID, immutable catalog revision and
previous published build. Identify a previous Store build from Store evidence. The installed
Store 2.1.1 build 5 is confirmed. See the [release baseline](store-release-provenance.md) for
its reconstructed source, matched symbol UUID and remaining archive gap. Record the approval
owner and reference when the scope is approved.

The inventory policy inherits the active, applicable feature IDs in the pinned catalog.
The change list is the delta against that inventory, with an independent change ID and a
feature ID for each effect. Use `added`, `changed`, `fixed`, `removed`, `disabled` or
`deferred`. Removed or disabled capabilities keep their IDs. A deferred change is recorded
for planning and stays outside the candidate delta. Use stable scenario IDs where acceptance
evidence will be required.

## Actual candidate

Record the exact integrated source SHA, bundle ID, version/build, schemes, build configuration,
flags, Xcode/SDK and architecture. Measure effective permissions and capabilities from the
signed artifact. Keep a complete PR and direct-commit inventory. Record linked dependencies
and model revisions, including models downloaded separately from the bundle. Store provenance
includes the exact exported artifact digest, architecture-specific dSYM UUIDs and the App
Store Connect build ID. Unknown measurements stay null until verified.

Give each candidate a new ID when the binary, source, build settings or artifact changes.
Review applies to the exact candidate and artifact digest. A replacement gets a pending review
and carries its own test results. Reference signed candidate evidence from
[#295](https://github.com/artemsemdev/VoxFlow/issues/295) and the human decision from
[#300](https://github.com/artemsemdev/VoxFlow/issues/300).

## Reconciliation

Compare normalized change IDs and their feature and kind against the approved scope.
Check the relevant edition's impact for shared code. A squash or cherry-pick may change
the commit SHA, so trace the original PR or commit to the integrated SHA and verified
effect using a patch comparison and targeted evidence. Record both references on the change.
Unresolved identity makes the change unverified. A source change with a different change ID
remains unplanned even if it happens to touch the same feature. Retain the full inherited
inventory via the catalog revision.

The [synthetic proposed scope](../../releases/templates/examples/synthetic-store-scope.json)
and [synthetic candidate](../../releases/templates/examples/synthetic-store-candidate.json)
illustrate a blocked comparison. All artifact and version identities in these examples are
fictitious.

| Change or question | Planned | Candidate | Decision owner |
| --- | --- | --- | --- |
| `STORE-FILE-ACCESS` | Change PERM-01 | Present with Store and Desktop impact from shared code | Architect verifies the integrated effect and Store coverage. |
| `STORE-RECOVERY` | Fix VOICE-01 | Missing | Release owner restores the change or obtains an explicitly revised scope approval. |
| `EXAMPLE-OPACITY` | Outside the scope delta | Unplanned PREF-01 change | Product owner decides whether to amend scope. Release engineering reconciles the actual candidate. |
| `STORE-ROUTING` | Deferred AUDIO-01 change | Out of candidate | Product owner retains the deferral. |
| Store JSON `generator` version | App Store spec at `75f5baa` declares Store 2.1.1 (5). | At that source revision the shared writer emits `VoxFlow 2.1.2` from `VoxFlowVersion.string`. The current release process aligns the generator with the **app** version, while the implementation uses a shared constant. A verified shipping Store export is still needed. | [#289](https://github.com/artemsemdev/VoxFlow/issues/289) verifies a Store JSON export. [#295](https://github.com/artemsemdev/VoxFlow/issues/295) confirms the intended app-versus-library semantics and the candidate value before a fix is selected. |

[Store spec at the reviewed revision](https://github.com/artemsemdev/VoxFlow/blob/75f5baae20ddeca17c7d50c3883f71e9d9addddd/app-store.yml) · [Shared version at the reviewed revision](https://github.com/artemsemdev/VoxFlow/blob/75f5baae20ddeca17c7d50c3883f71e9d9addddd/VoxFlowKit/Sources/VoxFlowCore/Version.swift) · [JSON writer at the reviewed revision](https://github.com/artemsemdev/VoxFlow/blob/75f5baae20ddeca17c7d50c3883f71e9d9addddd/VoxFlowKit/Sources/VoxFlowFiles/Writers/JSONWriter.swift)
