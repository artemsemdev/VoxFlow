# Store first-launch incident evidence

This is the investigation record for [#279 (VF-02)](https://github.com/artemsemdev/VoxFlow/issues/279).
Public-build reproduction is **blocked** pending a clean standard macOS account with access to
the Mac App Store build. The reported prompt, last usable user action and affected build remain unknown.

## Artifact and environment

| Item | Observed on 2026-12-03 |
| --- | --- |
| Public Store metadata | Germany storefront, version 2.1.1, bundle ID `dev.artemsem.voxflow.store`, macOS 15.0 minimum. [Listing](https://apps.apple.com/de/app/voxflow-offline-transcription/id6829487308?mt=12) · [Apple lookup](https://itunes.apple.com/lookup?id=6829487308&country=de&entity=macSoftware) |
| Public Store binary | Build number, shipping source revision and archive match are unknown. The repository records a candidate with build 5. [Store candidate record](../app-store/README.md) · [Provenance investigation #278 (VF-01)](https://github.com/artemsemdev/VoxFlow/issues/278) |
| Local host and installed artifact | macOS 27.0.1 (26A434), arm64. The installed app examined is Desktop 2.1.2 build 7, bundle ID `dev.artemsem.voxflow`, with local signing and no Store receipt. |
| Source verification | `develop` at [`67aed3a4c418`](https://github.com/artemsemdev/VoxFlow/commit/67aed3a4c4180b59ab5bc948663aa9298e6578ce). Codex reproduced the feature gate in a standalone source probe. Public app run, test device and reviewer are pending. |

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
Each case ran once. The existing hosted onboarding suite could not start because Xcode lacked
write access to its SwiftPM manifest cache. Its result is blocked.

This isolates one mechanism for a disabled Continue button in the reviewed source. The original user
report could describe a different prompt or stage, and the shipping binary is still unmapped.
See [VF-01](https://github.com/artemsemdev/VoxFlow/issues/278) before assigning a root cause.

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

To resume, make the published Store app available in a clean standard macOS account. Capture
its version and build before opening it. Then record the control and each observed denial above.
The current evidence can guide [#280](https://github.com/artemsemdev/VoxFlow/issues/280) after the
dependency is resolved.
