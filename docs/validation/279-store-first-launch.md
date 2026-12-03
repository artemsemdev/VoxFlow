# Store first-launch incident evidence

This is the investigation record for [#279 (VF-02)](https://github.com/artemsemdev/VoxFlow/issues/279).
Public-build reproduction is **blocked** pending a graphical login to the prepared standard macOS
test account. The Store build is installed and identified. The original reporter's prompt, last usable action
and affected build remain unknown.

## Artifact and environment

| Item | Observed on 2026-12-03 |
| --- | --- |
| Public Store metadata | Germany storefront, version 2.1.1, bundle ID `dev.artemsem.voxflow.store`, macOS 15.0 minimum. [Listing](https://apps.apple.com/de/app/voxflow-offline-transcription/id6829487308?mt=12) · [Apple lookup](https://itunes.apple.com/lookup?id=6829487308&country=de&entity=macSoftware) |
| Public Store binary | Installed from the Mac App Store and verified locally as 2.1.1 build 5, bundle ID `dev.artemsem.voxflow.store`. The Store receipt is present and strict code signature verification passed with Apple Mac OS Application Signing. The arm64 executable UUID is `6707C26E-2B37-3B47-B7A9-70D0B3F21152`. |
| Store provenance | The candidate record also says 2.1.1 build 5. Two available local Store dSYMs have different UUIDs from the installed executable. The shipping source revision, matching archive and matching dSYM are still unknown. [Store candidate record](../app-store/README.md) · [Provenance investigation #278 (VF-01)](https://github.com/artemsemdev/VoxFlow/issues/278) |
| Local host and separate Desktop app | MacBook Pro (MacBookPro18,2, Apple M1 Max), macOS 27.0.1 (26A434). Desktop 2.1.2 build 7 (`dev.artemsem.voxflow`) remains installed separately and signed locally. Its executable hash matched its pre-install copy. |
| Source verification | `develop` at [`67aed3a4c418`](https://github.com/artemsemdev/VoxFlow/commit/67aed3a4c4180b59ab5bc948663aa9298e6578ce). Codex reproduced the feature gate in a standalone source probe. Public app run and reviewer are pending. |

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

The source probe compiled `AppCapabilities.swift` with `-D APP_STORE` and evaluated the
unchanged `canContinue` getter from `OnboardingViewModel.swift` with a fake permission state
at the Permissions step. The expected and observed control was **enabled** with Microphone
granted and Accessibility false. The expected and observed denial was **disabled** with
Microphone denied and Accessibility false. An undetermined microphone also left it disabled.
Each source probe case ran once.

This isolates one mechanism for a disabled Continue button in the reviewed source. The original user
report could describe a different prompt or stage, and the shipping binary is still unmapped.
See [VF-01](https://github.com/artemsemdev/VoxFlow/issues/278) before assigning a root cause.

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

The host run uses simulated grants and disposable data. The recognition run uses synthetic files
and the real speech engine. The signed Store application's launch, system prompt, Finder Open With
and recovery on the prepared account remain the public build checks below.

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

To resume, log in to the prepared standard test account, launch the verified Store application
there and record the control and each observed denial above.
The current evidence can guide [#280](https://github.com/artemsemdev/VoxFlow/issues/280) after the
dependency is resolved.
