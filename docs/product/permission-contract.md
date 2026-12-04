# macOS permission contract

This is the product contract for [#280](https://github.com/artemsemdev/VoxFlow/issues/280).
The [product catalog](catalog.md) supplies the feature IDs. The rules below define expected
behavior for implementation and verification.

## Edition and permission boundaries

- **Store** records and inserts inside VoxFlow. Its shortcuts are active inside the app. A
  change of app or editor during an asynchronous capture start invalidates the original intent.
  Accessibility is outside the Store workflow.
- **Desktop** may offer global shortcuts and insertion into eligible external editors. These
  actions require Accessibility. With Accessibility unavailable, Files stays usable. An explicit
  in-app recording action can still offer the completed text on the clipboard, subject to the
  microphone, secure-input and exclusion checks.
- **Both editions** keep Files, model management, History and Settings available across every
  microphone state. A file job needs a valid speech model and access to its selected input and
  output. Model downloads need a connection and space. Viewing History and changing settings
  require access to their own local data. Only an action that actually records needs Microphone.

## First-run and recording routes

| Journey | Route and observable outcome |
| --- | --- |
| **A01** Clean file-only use | The first screen offers **Use Files**. It opens Files with access to **Models** and **Settings**. With the synthetic file, install a speech model if needed, select the input, transcribe and export TXT. The route has no microphone dialog, recording shortcut setup or practice recording. |
| **A02** Denial then export | If the user chooses **Set up dictation** and declines Microphone, put **Use Files** beside **Open Microphone Settings**. Export through the A01 path. A relaunch restores useful navigation and keeps launch free of microphone requests. |
| **A03** Resume or upgrade | If earlier onboarding stopped at a permission or recording step, expose **Use Files** immediately. Preserve settings, models and History. The person can explicitly return to dictation setup. |
| **A04** Settings return | Return from privacy settings to the prior screen. Refresh authorization on activation, show the current state and wait for an explicit recording action. Verify two consecutive recordings after recovery. |
| **A05** Restriction or revocation | Explain the restriction or loss of access, end any affected capture safely, and keep the A01 route available. The next eligible action begins a new capture after recovery. |

**Set up dictation** opens an explanation of what recordings are used for. The explicit
**Allow Microphone** action there, or an explicit **Record** or **Test microphone** action,
may prompt when the state is undetermined. Starting a recording checks the current input,
model and target. Returning from a prompt or model load only continues the original capture
while the intent and eligible focus still match.

Keep the two first-run choices keyboard reachable in reading order. Give **Use Files**
initial focus, use Tab to reach **Set up dictation**, and use Return to activate the focused
choice. Back returns to the preceding screen. On denial, move focus to **Use Files** and
keep the Settings action reachable next. Use visible labels and a textual status alongside
any icon or color. Include VoiceOver and keyboard-only runs in acceptance.

## Microphone and capture decisions

The **Files / Models / History / Settings** column concerns access to those screens and their
ordinary actions. Device selection can still list inputs, while **Test microphone** follows
the same grant as recording. The missing-model row calls out the separate requirement for
transcription.

| Scenario | Trigger or state | Files / Models / History / Settings | Dictation and fallback | Recovery and relaunch |
| --- | --- | --- | --- | --- |
| **VF03-MIC-01** | Undetermined at launch, or before the first recording action | Available. A01 is immediately usable. | On an explicit opt-in, request once. Cancelled or stale intent leaves the app idle. | Re-read the current state on activation and explicit retry. Launch and navigation leave the choice pending. |
| **VF03-MIC-02** | Granted before a recording action | Available. | Start only with an eligible input and ready model. In Store require active VoxFlow focus. Desktop external actions use the AX cases below. | On return from Settings, wait for a fresh recording action. The prior grant alone never starts a capture. |
| **VF03-MIC-03** | User denies the initial request or recording finds a denial | Available. Offer A02. | Stay idle. Show **Microphone access is off** and **Open Microphone Settings**. | Recheck when returning or explicitly retrying. If the link fails, show System Settings → Privacy & Security → Microphone. Follow a macOS relaunch requirement if shown. Launch stays prompt-free. |
| **VF03-MIC-04** | macOS reports a restriction, such as managed policy | Available. | Stay idle. Explain that this Mac restricts microphone access. Offer Files. | Recheck on activation and the next capture request after a policy change. If it persists, direct the user to the administrator. Suppress automatic retry and prompts. |
| **VF03-MIC-05** | A prior grant is lost before or during capture | Available, including any in-flight file job. | Stop affected capture when loss is observed, release the input and clear any deferred start. Preserve already finalized work and respect the existing History and editor privacy choices. | Recheck on activation and explicit retry. Re-grant in System Settings if available, relaunch if required and verify two explicit consecutive captures. |
| **VF03-AUD-01** | No usable input, including a disconnected explicitly selected device | Available. Audio settings shows the unavailable device. | Report **No microphone found** or **Selected microphone unavailable** as applicable. Keep the explicitly selected route. | Reconnect or explicitly select another input. Refresh the list on device change, activation and relaunch, then start a new capture. |
| **VF03-AUD-02** | Input exists but is busy | Available. | Report the busy input. Desktop may identify its owner when macOS reports it. Store uses a generic busy message when the owner is unavailable. | End cancels any pending retry. Desktop may retry the original still-active gesture after a fresh preflight. A new explicit action can retry after the input frees. Relaunch clears pending intent. |
| **VF03-MDL-01** | Missing or unusable speech model | All screens available. Files can accept a selection. Transcription waits for a verified model. | Offer **Open Models**. An installed model becoming ready must respect the current capture intent and focus. | Download or choose a verified model, then retry. Preserve selectable files and the current task. Relaunch rechecks model readiness. |

## Other grants

| Scenario | Trigger and affected feature | Denial, fallback and recovery |
| --- | --- | --- |
| **VF03-AX-01** | Desktop user enables global shortcuts, external insertion or typed snippets in another app | If AX is unavailable or revoked, global hooks and cross-app writes stay unavailable. Offer **Open Accessibility Settings** and an explicit in-app/clipboard path. Preserve the final result when an insertion fails, and avoid additional writes to a lost or unsafe target. Recheck on activation and explicit retry. [#144](https://github.com/artemsemdev/VoxFlow/issues/144) |
| **VF03-AX-02** | Store capture or focus change | Keep insertion local. If focus becomes ineligible before capture begins, abandon the stale request. If the editor changes after capture, preserve the result via the in-app result or existing clipboard behavior. Store has no AX setting, prompt or external insertion route. |
| **VF03-CON-01** | User enables **Learn names from Contacts** in Dictionary | On denial, restriction or revocation, turn off import and leave manual Dictionary edits and other workflows available. Offer Contacts privacy settings when actionable. Re-read on activation or an explicit retry and only resume on a new opt-in. |
| **VF03-NOT-01** | Notification Center checks authorization after an eligible model install or file export while the app is in the background. The first undecided completion can request alerts and sound. | The result remains in Files or Models. The app reads the saved decision on later completions, suppresses denied alerts and uses changes made in System Settings on the next completion. |
| **VF03-FILE-01** | User selects an input or a queued input loses access | Cancellation leaves the queue unchanged. Missing input access affects only that item. Offer **Choose file again** or remove the row, while eligible rows keep running. Secure Store access through queue, retry and the final reader for that file. On relaunch revalidate any queued reference before opening it. |
| **VF03-FILE-02** | User chooses an output folder, or its scope, volume or writable space is lost | Cancel keeps the prior destination. Show a clear destination error or a visible fallback to the edition's default. Retain the completed transcript so **Choose folder** or **Save as** can retry without recognition or silent overwrite. Revalidate the stored bookmark at relaunch. |

## Evidence and handoff

| Edition and environment | Observed evidence | Outstanding acceptance |
| --- | --- | --- |
| Store 2.1.1 build 5 on MacBook Pro M1 Max, macOS 27.0.1 | Installed public artifact, receipt and executable identity were verified in [#279](https://github.com/artemsemdev/VoxFlow/issues/279). | Shipping source SHA, fresh-account system prompt, A01–A05 runtime observations and signed-sandbox file grants remain open. |
| Reviewed source at [`8dff91a7be1e`](https://github.com/artemsemdev/VoxFlow/commit/8dff91a7be1e531706193bb8592fadbb1919bf45), Xcode 27.2/macOS 27.0.1 arm64 | Architect source review and automated host evidence. The Store-scope source gate disables Continue on microphone denial. Shared permission code currently folds restricted into denied. The app-hosted checks simulate system grants, and synthetic audio passed the main export suite. [Incident evidence](../validation/279-store-first-launch.md) | Verify the new file-only wording, keyboard focus, relaunch and real grants against the contract. |
| Desktop 2.1.2 build 6 | Historical local release and test scope are recorded. [Release evidence](../delivery/2.1.2.md) | Real Accessibility revocation and clipboard fallback are tracked in [#144](https://github.com/artemsemdev/VoxFlow/issues/144). |

Use A01/A02/A03 and SETUP-01, FILE-01, MODEL-01 and EXPORT-01 for
[#282](https://github.com/artemsemdev/VoxFlow/issues/282). Use A04/A05, PERM-01 and VOICE-01 for
[#283](https://github.com/artemsemdev/VoxFlow/issues/283). Keep VOICE-02, optional grants,
and file scope cases in [#284](https://github.com/artemsemdev/VoxFlow/issues/284) and
[#289](https://github.com/artemsemdev/VoxFlow/issues/289) as applicable.
[#304](https://github.com/artemsemdev/VoxFlow/issues/304) maps the journey and scenario IDs to
automated and physical tests. Record edition, version/build, source SHA, OS/device, expected
and observed results and reviewer for each check. Use synthetic data and keep raw diagnostics private.

Source entry points for the contract are the [edition switch](../../VoxFlow/System/AppCapabilities.swift),
[permission bridge](../../VoxFlow/Dictation/Permissions.swift),
[capture preflight](../../VoxFlow/Dictation/PreflightBuilder.swift) and
[first-run gate](../../VoxFlow/Onboarding/OnboardingViewModel.swift).
