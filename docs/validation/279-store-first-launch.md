# Store first-launch incident evidence

This is the investigation record for [#279 (VF-02)](https://github.com/artemsemdev/VoxFlow/issues/279).
Public-build reproduction is **blocked**. The signed Store installation and its source
checkpoint are identified. The original reporter's prompt, last usable action and affected
build remain unknown. The source probe reproduces a disabled Continue action at Permissions
when Microphone is denied.

## Artifact and environment

| Item | Observed on 2026-12-03 |
| --- | --- |
| Public Store metadata | Germany storefront, version 2.1.1, bundle ID `dev.artemsem.voxflow.store`, macOS 15.0 minimum. [Listing](https://apps.apple.com/de/app/voxflow-offline-transcription/id6829487308?mt=12) · [Apple lookup](https://itunes.apple.com/lookup?id=6829487308&country=de&entity=macSoftware) |
| Public Store binary | Installed from the Mac App Store and verified locally as 2.1.1 build 5, bundle ID `dev.artemsem.voxflow.store`. The Store receipt is present and strict code signature verification passed with Apple Mac OS Application Signing. The arm64 executable UUID is `6707C26E-2B37-3B47-B7A9-70D0B3F21152`. |
| Store provenance | Rechecked on 2026-12-04. App Store Connect ties the live version to build 5. Its installed executable matches the archive-intermediate dSYM. The upload record reconstructs source checkpoint `a205067dc2d6e55e87c91341ac62ca0b206304fe`. The complete original archive is unavailable. [Provenance baseline](../delivery/store-release-provenance.md) |
| Local host and separate Desktop app | MacBook Pro (MacBookPro18,2, Apple M1 Max), macOS 27.0.1 (26A434). Desktop 2.1.2 build 7 (`dev.artemsem.voxflow`) remains installed separately and signed locally. Its executable hash matched its pre-install copy. |
| Source verification | Codex repeated the standalone probe with `APP_STORE` using [the reconstructed upload checkpoint](https://github.com/artemsemdev/VoxFlow/commit/a205067dc2d6e55e87c91341ac62ca0b206304fe). The relevant onboarding and launch files were also compared to `develop` at `e5ef72340c0f2c9b1ea7f13b878c2759c7b4af29`. |

## Source timeline

1. On first launch the delegate closes the main window and opens onboarding while its completion
   flag is false. [Launch routing](../../VoxFlow/App/AppDelegate.swift)
2. At the Permissions step, **Allow…** requests microphone access through AVFoundation. Store
   compiles with Accessibility disabled. If microphone access is denied, **Continue** stays
   disabled because the shared gate requires the microphone. [Permission step](../../VoxFlow/Onboarding/OnboardingSteps.swift) · [Continue button](../../VoxFlow/Onboarding/OnboardingWindow.swift) · [Gate](../../VoxFlow/Onboarding/OnboardingViewModel.swift) · [Edition switch](../../VoxFlow/System/AppCapabilities.swift) · [System permission bridge](../../VoxFlow/Dictation/Permissions.swift)
3. The app has separate menu commands to open the main window and a Finder open-URL path to Files.
   The file importer only enqueues successfully selected URLs. Whether these routes offer a usable
   way out of the first-run window on the public build is open. [Menu commands](../../VoxFlow/App/VoxFlowApp.swift) · [Finder open](../../VoxFlow/App/AppDelegate.swift) · [File import](../../VoxFlow/Files/FilesPage.swift)
4. Contacts authorization starts from Dictionary's opt-in. The notification coordinator asks
   on an eligible background model or file completion. These are separate triggers to check
   if they are offered on the public build. [Contacts import](../../VoxFlow/Content/Dictionary/ContactsImport.swift) · [Notifications](../../VoxFlow/Notifications/NotificationCoordinator.swift)

The probe compiles the recorded checkpoint's `AppCapabilities.swift` with
`-D APP_STORE` and uses the unchanged `canContinue` getter with simulated
permission state at the Permissions step.

| Source configuration | Expected Continue | Observed Continue | Reproductions |
| --- | --- | --- | ---: |
| Microphone granted, Accessibility omitted | Enabled | Enabled | 1 of 1 |
| Microphone denied, Accessibility omitted | Disabled | Disabled | 1 of 1 |
| Microphone undetermined, Accessibility omitted | Disabled | Disabled | 1 of 1 |

The installed bundle's microphone usage description refers to listening only
when dictation starts and local audio processing. No native dialog appeared
during the source probe, so its on-screen text and issuing process remain
unobserved. The probe isolates a mechanism that can stall onboarding. There
is no evidence tying the original user's report to that mechanism or establishing
a crash, a failed installation or an unusable Files path.

## Automated validation in Xcode

Xcode 27.2 ran the application-hosted tests in an isolated worktree on the Mac above.
The run recorded **788 passed, 57 skipped, zero failures**. A command-line attempt stopped
at SwiftPM sandbox setup before any tests ran. The same project ran from the Xcode app.

| Evidence from the host run | Passed |
| --- | ---: |
| Onboarding view model, including Store-scope microphone grant/denial, model download and completion | 22 |
| Files state, queue, result navigation and automatic exports | 16 |
| Export coordinator, including a real temporary TXT output and destination failure handling | 7 |
| Input security-scope lifetime using a fake URL accessor | 1 |
| Menu bar view model, including opening the main window, History and Settings | 13 |
| Dictionary including Contacts denial via fake authorization | 21 |
| Notifications including background completion and click routing via a fake poster | 11 |

A second Xcode run used `VoxFlowSpeechTests` and the installed Whisper Small model with
`VOXFLOW_E2E_MODEL`. It recorded **56 passed, two skipped and three failed**. The baseline
19 synthetic-audio scenarios and cancellation recovery passed, including recognition and export
to temporary TXT, SRT, VTT, JSON and Markdown files. The three failures reproduced the existing
strict phrase mismatches in the additional long Russian `incident`, `explanation` and `proposal`
cases. [Baseline test setup](../testing/transcription-e2e.md) · [Known Small failures](../testing/russian-longform-e2e.md)

On 2026-12-04 the standalone AppKit fixture ran under XCUITest. Earlier
Xcode attempts had timed out during automation-mode startup or failed to
resolve AppKit controls by their labels. A retry in the graphical session
with explicit fixture accessibility identifiers passed both simulated cases.
The allowed path enabled Continue and reached the next step. The denial
path kept Continue disabled and remained at Permissions. No native
authorization was requested by the fixture.

The host run uses simulated grants and disposable data. The recognition run uses synthetic files
and the real speech engine. The full Desktop baseline and its separate Store gaps are in the
[coverage report](../testing/coverage/README.md).

## Public build scenarios

Run the granted control first. Use fresh test state for each denial so one previous choice cannot
mask a later prompt. Use the repository's [synthetic English fixture](../../VoxFlowKit/Tests/VoxFlowSpeechTests/Fixtures/e2e-en.wav)
for file import and TXT export. Record the stage, exact prompt and issuing app if a prompt is
shown, last usable action, time and result. Keep any raw logs and account details private.

| Scenario | Expected check | Result |
| --- | --- | --- |
| Install and grant Microphone at first run | Reach Files through onboarding, install a speech model, import the synthetic file and write TXT. Record whether any prompt occurs before onboarding. | Blocked, 0 public runs |
| Deny Microphone at first run | Record the Permissions step outcome and whether Files can be reached through normal navigation, reopen, relaunch, menu bar and Finder Open With. Try export and check recovery after changing Microphone in Settings. | Blocked, 0 public runs |
| Decline Contacts if offered | Check that manual Dictionary entry and Files still work, and record how the optional import is recovered. | Blocked, 0 public runs |
| Decline notifications if offered | Complete a background download or file job and check whether it still finishes and exports. | Blocked, 0 public runs |
| Cancel file picker before selecting an input | Check that Files remains usable, the queue is unchanged and retry with a selected file can export. | Blocked, 0 public runs |

## Disposition and follow-up

The XCUITest public-build entry point rejects the active administrator session
before launching VoxFlow or changing its authorization. A session check on
2026-12-04 found no accessible logged-in standard graphical account. The
public signed build remains unexecuted in a clean session.

The incident remains open for its public-build control and denial runs. On a
dedicated macOS test session, reproduce the matrix on Store 2.1.1 (5), recording
navigation, relaunch, Settings recovery and export even when a prompt is absent.
[#286](https://github.com/artemsemdev/VoxFlow/issues/286) covers the deterministic
successor-candidate journeys. [#296](https://github.com/artemsemdev/VoxFlow/issues/296)
owns signed-device permission evidence, including the before-fix comparison
where possible. [#280](https://github.com/artemsemdev/VoxFlow/issues/280) records
the already agreed permission contract. These follow-ups retain the live
acceptance checks and their evidence requirements.
