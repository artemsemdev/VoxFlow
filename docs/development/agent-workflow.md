# One-issue agent workflow

Use this workflow for one GitHub issue at a time. Follow
[CONTRIBUTING.md](../../CONTRIBUTING.md) for branch names, PR size, Git identity and tests.

## Start checklist

- Read the current issue and its acceptance criteria. Record the issue number, edition, feature
  and scenario IDs where applicable, the current remote `develop` SHA, and existing relevant PRs.
- Check GitHub dependency links and the prerequisites named in the issue. Record the evidence that
  satisfies each. If one is missing, name the exact gap and stop work that needs it.
- Identify the allowed paths, deliverable and stop condition. Create one isolated worktree on
  `feature/<issue>-<slug>` from the reviewed `develop` SHA for implementation. Keep onboarding and
  CI changes in separate, non-overlapping workstreams.
- Establish the starting behavior before editing. For behavior changes, save the smallest
  reproducible regression and its baseline outcome. Use synthetic data, test accounts and fakes.
- Record who can review, merge or accept physical evidence. Apply any explicit standing authority
  given by the repository owner to this task.

## Briefs to copy

### Investigation

> Investigate #ISSUE for EDITION at DEVELOP_SHA. Confirm blockers and read the linked evidence.
> Reproduce the smallest synthetic case. Record the stage, expected and observed behavior, count,
> commands and exact remaining gap. Stop before implementation unless the issue calls for it.
> Deliver the report in the requested handoff. A report-only task can finish without a code PR.

### Implementation

> Implement #ISSUE for EDITION from DEVELOP_SHA in an isolated worktree. Touch ALLOWED_PATHS.
> Establish the baseline failure, make the smallest complete change, and run the relevant checks.
> Return the exact head SHA, before/after evidence, affected feature and scenario IDs, skipped
> checks with reasons, and the next reviewer. Stop at a reviewable PR unless merge was authorized.

### Independent verification

> Independently verify PR #PR for issue #ISSUE at HEAD_SHA against BASE_SHA.
> Check the acceptance criteria, examine the diff, rerun the documented checks and identify
> the actual edition and build for each observation. Record your identity and result as
> approved, changes requested or blocked. Cite missing tests and physical scenarios explicitly.
> Report changes in head SHA so the previous review can be repeated.

## Evidence and authority

Use the [PR template](../../.github/pull_request_template.md) for acceptance evidence.
Label an unexecuted check as skipped or blocked with its reason and next owner. Automated source,
mock and build checks carry only the scope they exercised. Preserve original failures and test
thresholds. A reviewed adjustment to a test must explain why the original expectation no longer
applies. Record only observed passes.

| Step | Evidence and authority |
| --- | --- |
| Source or code review | Review the named head SHA and test evidence. Record the reviewer or authorized self-review workflow. |
| Physical acceptance or a system dialog | Use a known edition and build in an isolated test session. Record who controls the device, the prompt and outcome. Leave authentication and live system permission decisions to the authorized operator. |
| App Store Connect and release | Hand off the candidate identity and findings to the authorized release owner. Keep submission, publication and approval as distinct actions. |
| Merge | A green check supports a merge. The repository owner authorizes merges explicitly or through a standing rule applicable to the change. |

Routine issue work ends with evidence and handoff. Merging, publishing and modifying live system
permissions require their own applicable authorization. Keep raw logs, credentials, personal audio
and transcripts private. Share only redacted metadata and synthetic results.

## Synthetic dry runs

These examples demonstrate the workflow and do not record actual runs or approvals.

| Issue and stop condition | Example handoff |
| --- | --- |
| [#282](https://github.com/artemsemdev/VoxFlow/issues/282) — baseline regression | Store-scope fixture, hypothetical head `abc1234`, `FILE-01` / `A02`. A focused test simulates mic denial, then tries to reach Files. Expected: a file-only route. Observed: Continue disabled and Files unreachable. Command: `xcodebuild -scheme VoxFlow -only-testing:VoxFlowTests/FileOnlyJourneyTests/denialKeepsFilesAvailable test` (illustrative test name). Status: failed. Handoff: implement the route, rerun the identical assertion and attach the real signed-app export result separately. |
| [#279](https://github.com/artemsemdev/VoxFlow/issues/279) — unavailable physical check | Store 9.9.0 build 900 (synthetic identity), `PERM-01` / `A02`. Expected: observe the first system prompt and record whether Files can export after denial. No authorized clean graphical session was available. Status: blocked, zero attempts, no command run. Handoff: a test operator provisions the isolated session and returns the prompt owner, exact text, edition/build, result and reviewer. |
