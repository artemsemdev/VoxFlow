# Store first-launch incident evidence

This is the investigation record for [#279 (VF-02)](https://github.com/artemsemdev/VoxFlow/issues/279).
Investigation outcome: **bounded, with the original report unconfirmed**. Public Store
2.1.1 (5) received zero clean runs. The developer build reproduced the Permissions
block and still processed a file through an alternate route. The successor's signed-device
acceptance remains tracked by [#296](https://github.com/artemsemdev/VoxFlow/issues/296).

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

## Developer build on 2026-12-04

Codex built `VoxFlowStore` Debug from [`develop` at `8a6484fe`](https://github.com/artemsemdev/VoxFlow/commit/8a6484fe243f3a05897841fffac842c097d5268b)
with Xcode 27.2 on the arm64 Mac listed above. The app retained the Store sandbox
and `APP_STORE` configuration. It used ad hoc signing plus an isolated bundle ID,
display name and keychain namespace. The sandbox was fresh at launch. A local
Whisper Small fixture was copied into the developer container to exercise recognition.

| Developer check | Observed result |
| --- | --- |
| First launch and Permissions | XCUITest saw the welcome screen and reached Permissions once. Continue was disabled without a microphone grant. |
| Native microphone prompt | XCUITest stopped while resolving the system dialog. The second request through the interface showed no dialog. Grant and denial outcomes remain unobserved on the developer app. |
| Alternate Files route | On the Permissions screen, Command-O then Command-6 opened Files. The native picker imported the repository's synthetic WAV. |
| Local recognition and export | One WAV completed. Files showed Done and wrote a 169-byte TXT in the developer sandbox. SHA-256 `3cd16f5826be1a7575171cfec7bd50062799698c7a7854523e78f1ccce350875`. |

## Historical public-build matrix

The public-build runner required a clean, dedicated standard macOS graphical
session. No accessible session was available on the test host. The original
reporter's version, prompt and last usable action remain unknown.

| Historical scenario | Intended check | Public 2.1.1 (5) result |
| --- | --- | --- |
| Install and grant Microphone at first run | Reach Files through onboarding, install a speech model, import the synthetic file and write TXT. Capture any earlier prompt. | Blocked, 0 runs |
| Deny Microphone at first run | Record the Permissions step, normal navigation, reopen, relaunch, menu bar, Finder Open With, export and recovery in Settings. | Blocked, 0 runs |
| Decline Contacts if offered | Check manual Dictionary entry and Files, then record how the optional import is recovered. | Blocked, 0 runs |
| Decline notifications if offered | Complete a background download or file job and check whether it still finishes and exports. | Blocked, 0 runs |
| Cancel file picker before selecting an input | Keep Files usable and the queue unchanged. Retry and check export. | Blocked, 0 runs |

## Disposition and follow-up

The owner accepted the scoped investigation as complete for M1 and will ship
a successor from `develop`. The open public-build results remain explicit
historical gaps. [#282](https://github.com/artemsemdev/VoxFlow/issues/282) owns
the file-only onboarding fix. [#286](https://github.com/artemsemdev/VoxFlow/issues/286)
covers the deterministic successor-candidate journeys, including A02.
[#296](https://github.com/artemsemdev/VoxFlow/issues/296) owns the live permission
checks above on the signed successor before release, with a historical
comparison where possible. That gate includes the granted control, independent
denials, recovery and on-disk export. Keep the exact prompt, issuing app,
build, macOS version, outcome and count in the signed QA matrix.
