# VoxFlow

[![CI](https://github.com/artemsemdev/VoxFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/artemsemdev/VoxFlow/actions/workflows/ci.yml)
[![CodeQL](https://github.com/artemsemdev/VoxFlow/actions/workflows/codeql.yml/badge.svg)](https://github.com/artemsemdev/VoxFlow/actions/workflows/codeql.yml)

Native macOS transcription that never leaves your Mac. Swift 6, SwiftUI, whisper.cpp on Metal.
macOS 15+, Apple Silicon.

VoxFlow 2 is a from-scratch rewrite with file transcription, system-wide dictation,
local style cleanup and MCP integration.

**Latest release: [2.1.2](https://github.com/artemsemdev/VoxFlow/releases/tag/v2.1.2), build 6.**
This patch prevents microphone tap-installation exceptions from terminating the app. See the
[release record](docs/delivery/2.1.2.md) for validation and remaining manual-test gaps.
The downloadable app uses the local VoxFlow Dev signature and is not notarized.

A separate sandboxed [Mac App Store edition](docs/app-store/README.md) preserves the original interface
and supports dictation inside VoxFlow. Its uploaded candidate awaits owner inspection before Apple review.
Its features and storage are separate from the desktop release described below.

The next Store build offers **Use Files** during setup without microphone access.
Choose **Set up dictation** in Settings when you want to enable recording.

## What works today (2.1.2)

The next Store and desktop builds release a selected microphone promptly between recordings.

- Microphone tap failures report a recording error; changed hardware formats are rejected before conversion.

- History provides separate original/inserted copy actions with visible Copied confirmation. The next
  build preserves encrypted history in a degraded state after a key loss, including after relaunch.

- Expanded History keeps inserted text inside its column during layout measurement and resizing.

- Settings → General offers a live 20–100% main-window opacity slider, saved across relaunches.

- Files and settings controls share consistent alignment; Home adapts to narrow windows and card
  rows stay aligned. See the [visual alignment audit](docs/validation/alignment-2026-09-12/README.md).

- Quitting during file transcription or dictation asks whether to finish and save first, quit immediately, or cancel.
  Confirmed exit waits for both speech and style models to release native resources, including pending loads.

- Drop audio or video files on the window or the Dock icon, use Finder's Open With, or File › Open.
  MP3, WAV, M4A/AAC, FLAC, AIFF, CAF, MP4, MOV are accepted; anything else is rejected on drop.
- A queue with progress and an ETA, Stop with a confirmation above 10 %, a confirmation for drops
  over four hours, failed rows that never stall the queue, a "2×" badge for duplicate drops.
- Transcripts saved to `~/Transcripts` in the format you chose — TXT, SRT, VTT, JSON or Markdown —
  and re-exported to any other format instantly, without re-processing. Spec: [docs/formats.md](docs/formats.md).
- Selected output folders restore through security-scoped bookmarks. Unavailable or stale folders
  fall back to Transcripts with a visible notice; exports retain access while their files are written.
- A result view with Sentences / Short / Long segment lengths, search, Copy, Save as… and Reveal in
  Finder. Preview and export share the chosen segmentation without running recognition again.
  Optional cleanup renders rules instantly and improves transcripts up to 150 words with the
  installed local style model; timing is preserved and the displayed word count follows cleanup.
- Settings › Models: download Whisper large-v3-turbo (default, 1.6 GB) or Whisper small (480 MB),
  pause and resume, checksum verification before a model counts as installed, remove.
- Everything on this Mac: audio is processed in memory and discarded; the only network action is a
  model download you start. No account, no analytics.

### Dictation

- Microphone dictation skips near-silent windows and uses a bundled local speech detector to
  reject background noise before Whisper decodes it, reducing invented text during pauses.
- File transcription also uses the local speech detector; recognized segment times are bounded
  by the source audio duration before they reach previews or subtitle exports.
- Recognition compares five candidate sequences to reduce errors in connected speech. See the
  [Russian quality comparison](docs/testing/russian-recognition-fix.md) for measurements and
  remaining mistakes on long recordings.

- Claude Desktop can launch the signed app with `--mcp-stdio`, using its own client approvals
  without Node, a bearer token or an HTTP listener. See the MCP client runbook for configuration
  and the distinction from HTTP Connected clients and revocation.

- Hold fn anywhere to dictate (double-tap for hands-free); a floating Flow Bar HUD shows listening,
  processing and the result. Recognized text is inserted into the focused field via Accessibility,
  or copied to the clipboard when there isn't a text field; finished dictations save to encrypted
  history unless the Privacy toggle turns that off.
- Recognized windows appear in the focused text field while speaking. Final cleanup updates only
  that capture's text; moving focus, editing the field or moving its caret stops further writes and
  copies the full final result once. Escape stops capture and keeps text already inserted.
  Onboarding and History scratchpads retain final-only insertion.
- At dictation's ten-second window limit, recognition prefers a recent short pause and carries
  the remaining audio into the next window, reducing word cuts in long sentences.
- The Flow Bar names an app holding exclusive access to the microphone when macOS reports its
  owner. When that app releases the device, a still-active dictation gesture retries with fresh
  permission and target checks. Releasing push-to-talk, cancelling, or re-inserting the last
  dictation cancels that wait; a different dictation shortcut replaces it.
- File transcription yields the shared speech engine between ten-second windows; pending
  dictation takes priority over the next file window. On first use, Files and Settings show the
  model's explicit “Loading into memory…” phase; one shared load serves both Files and dictation.
- File decoding reads on demand and checks Stop between read/conversion chunks. Automatic language
  detection retains a 30-second prefix; transcription then uses a rolling 10.2-second lookahead,
  without keeping the full decoded recording in memory or writing a temporary audio copy.
- Settings › Audio lets you choose and remember a specific microphone for Fn and “Test microphone”,
  or follow System Default. An unplugged selected microphone never silently switches to another input.
- Switching microphones keeps captured audio and accounts for the restart gap in transcript
  timing. Losing all input devices stops capture with “No microphone found”; Settings › Audio
  follows the current device even when dictation is idle.
- Settings › Audio can suppress microphone noise using Apple's voice processing, with explicit
  minimum/standard/maximum reduction of other audio. Processing defaults off. “Test microphone”
  records up to five seconds and plays it back from memory; Stop or leaving Audio cancels the test.
  See [microphone processing](docs/audio-processing.md) for the public API's coupling and limits.
- Needs Microphone and Accessibility permission, and Contacts (optional — only prompted if you turn
  on "Learn names from Contacts" on the Dictionary page). First launch walks a five-step onboarding
  window (welcome, permissions, hotkey mode, model, try it) with buttons to grant each permission
  and a scratchpad to try dictation before the main window opens; SETUP.md explains how to reset it.
- When Accessibility is denied, the Flow Bar keeps the transcript on the clipboard and offers
  “Can't type here · Open Settings” to open the Accessibility pane.
- VoxFlow's own window is frontmost at launch, so click into the text field you want to dictate
  into (e.g. TextEdit) before the first fn press, or the dictation lands on the clipboard instead.
- The sidebar shows on-device processing and the app version. Model-download request bytes are
  not shown as a privacy indicator; audio recognition and style cleanup run locally.
- History page: browse local calendar-day groups, search past dictations and filter by app or date,
  expand a row for the full
  transcript, Edit, Copy, Delete with Undo; right-click an inserted word to add it to Dictionary.
  The expanded row shows the resolved style, actual removed fillers and available low-confidence
  raw-word annotations. Settings › Hotkeys records
  Push-to-talk, Hands-free, Cancel and Re-insert last bindings, checks known system/VoxFlow conflicts,
  and updates the live monitor and HUD hints. Re-insert uses a fresh privacy-checked target and
  supports the current session with history disabled. fn guidance opens Keyboard settings. Audio
  (input device, silence-stop, hands-free) and Privacy (encrypt-at-rest toggle, retention) are
  built.
- Home page: today's words/dictations/speaking pace/time saved, a 7-day word chart with a streak,
  your last 4 dictations, and (before your first dictation) a Setup card that tracks permissions,
  the speech model and your hotkey live. Settings › General: launch at login, show in menu bar,
  start/end sounds, appearance (Light/Dark/System), Flow Bar position, dictation language.
- Settings › MCP Server: a loopback-only MCP server (`127.0.0.1`, tokened) that Cursor or Claude
  Desktop (via `mcp-remote`) can connect to and use as a tool — `transcribe_file`, `dictate` and
  `search_history` (off by default). A floating approval dialog gates every new client by name and
  process, Connected clients lists who's approved with Revoke, and a path policy keeps
  `transcribe_file` to files inside your home directory that you'd already open yourself. See
  [docs/runbooks/connect-an-mcp-client.md](docs/runbooks/connect-an-mcp-client.md) and
  [ADR-008](docs/adr/008-loopback-mcp-server.md).
- Menu bar: click the status item for today's stats, a hands-free toggle, quick actions (History,
  Settings, the language picker) and "Pause dictation for 1 hour" — fn does nothing while paused,
  and the menu bar header reads "Paused until 10:41" until you resume. A model finishing a download
  or a file finishing transcription while the window is in the background sends a notification
  (never for an error) that takes you straight to Models or the result when you click it. See
  [ADR-006](docs/adr/006-menu-bar-and-notifications.md).
- Dictionary page: add names, terms, products and places with an optional phonetic hint; recognised
  words feed the speech engine directly, and "Learn names from Contacts" imports names locally.
- Snippets page: define a trigger (e.g. `/sig`) and a body with `cursor`/`date`/`clipboard`/`app`
  placeholders; say "slash sig" while dictating or type `/sig` in an accessible text field in
  another app to expand it (Accessibility permission required), including VS Code and other
  Chromium/Electron editors. Secure fields and excluded apps are skipped. If a longer trigger shares its
  prefix, such as `/sig2`, finish `/sig` with a space. `cursor` (also `{cursor}`) places
  the caret within the inserted text when the target supports Accessibility selection.
- Styles page: pick a rewrite tone (Formal, Casual, Very casual, Verbatim) and per-app overrides;
  rule-based styling (fillers removed, punctuation and capitalization added) runs on every
  dictation before it's inserted — see [ADR-005](docs/adr/005-rule-based-styling-pipeline.md).
- On-device style cleanup: an optional local LLM (Qwen2.5 3B Instruct via llama.cpp, Settings ›
  Models) rewrites the tone step for Formal/Casual/Very casual on top of the same rule pass, with
  automatic fallback to rule-based styling whenever the model is absent, still loading, too slow
  or produces a bad answer. Formal and Very casual compare the source and reply languages; a
  detected language change or unidentifiable language falls back to rules instead of a translation.
  Casual preserves the exact word order after configured filler removal: only punctuation and
  capitalization may change; added, removed or replaced words fall back to rule cleanup.
  Live dictation bounds styling by the time left after speech recognition,
  reserving one second for completion. The style model unloads after five idle minutes or macOS
  memory pressure, then reloads lazily on the next styled request. "Re-style ▾" on
  a History row rewrites a past dictation into another tone without re-recording and copies the
  result; Files' result view can "Apply {Style} cleanup" to instantly rewrite every segment of a
  finished transcript (rule-based only, no re-processing) — see
  [ADR-007](docs/adr/007-llm-styling-on-llama-cpp.md).

## Delivery status

File transcription, dictation, History, Dictionary/Snippets/Styles, local Qwen cleanup and
HTTP/native-stdio MCP are included in 2.1.1. Physical acceptance checks still pending are
tracked in the [hardware checklist](docs/HARDWARE-ACCEPTANCE.md). Developer ID signing,
notarization and auto-updates remain future distribution work.

Tracking issue: [#105](https://github.com/artemsemdev/VoxFlow/issues/105). The product design is the
Claude Design canvas checked in at [design/](design/).

## Requirements

- macOS 15 or later on Apple Silicon (Intel Macs are not supported).
- To build: Xcode 26.x and [XcodeGen](https://github.com/yonaskolb/XcodeGen) (`brew install xcodegen`).
- Models are downloaded on demand into `~/Library/Application Support/VoxFlow/Models`.

Download the ZIP and SHA256SUMS from the [latest release](https://github.com/artemsemdev/VoxFlow/releases/latest),
or build using your own local signing identity (see [SETUP.md](SETUP.md)). The published local
signature is not a notarized installer for other Macs.

## Build and test

```bash
xcodegen generate                       # creates VoxFlow.xcodeproj (gitignored)
xcodebuild -xcconfig Build.xcconfig -scheme VoxFlow -destination 'platform=macOS,arch=arm64' build test
```

Package-only tests, no Xcode project needed:

```bash
cd VoxFlowKit && swift test
```

Open `VoxFlow.xcodeproj` in Xcode to run the app (scheme `VoxFlow`). `VoxFlow/Info.plist` is
generated by XcodeGen from `project.yml` (`info.properties`) and is not committed: add usage strings
such as `NSMicrophoneUsageDescription` to `project.yml`. Integration tests that need a Whisper model
look in `~/Library/Application Support/VoxFlow/Models` and skip with a reason when none is installed.

For the opt-in real-model transcription quality matrix (including long Russian/English sentences),
commands and measured failures, see [the E2E audit](docs/testing/transcription-e2e.md).
Eight additional Russian cases, from 16 seconds to 4 minutes 17 seconds, are covered in the
[long-form Russian audit](docs/testing/russian-longform-e2e.md).

## Layout

| Path | What |
|---|---|
| `project.yml` | XcodeGen definition of the app target and the `VoxFlow` scheme |
| `VoxFlow/` | SwiftUI app shell: App, MainWindow, Files, Settings, Design (per-screen folders appear with their phase) |
| `VoxFlowTests/` | App-layer tests (view models, navigation) |
| `VoxFlowKit/` | SwiftPM package with all logic: Core, Audio, Speech, Models, Files, Dictation, Storage, Styling, MCP |
| `design/` | The Claude Design canvas that is the product spec |
| `docs/adr/` | Architecture decision records |
| `docs/formats.md` | Transcript output format specification |
| `docs/superpowers/` | Design specs and implementation plans (pre-2.0 documents refer to the old `v2/` prefix) |
| `scripts/` | CI helpers (`affected_tests.py`) |
| `spikes/` | Throwaway benchmarks (not built in CI) |

## CI

`.github/workflows/ci.yml` runs a ladder so a small change does not pay for a full macOS build:

| Changed files (PR) | What runs |
|---|---|
| only `docs/**`, `design/**`, `*.md` | nothing on macOS; `result` is green |
| `scripts/**` | Python unit tests for the CI scripts (Ubuntu) |
| `VoxFlowKit/**`, modules the app does not link | `swift test` for the changed modules and their dependents, derived from `swift package describe` by `scripts/affected_tests.py` |
| `VoxFlow/**`, `VoxFlowTests/**`, `project.yml`, `Package.swift`/`Package.resolved`, a module the app links (per `product:` in `project.yml`), any other path in the repository, the workflow itself, or PR label `ci:full` | full `VoxFlow` scheme: build + all tests |

Every pull request runs the classify job and `result` (seconds on Ubuntu) so the required check
always exists. Adding the `ci:full` label to an open PR starts a full run. Pushes to `develop`/`master`
and manual runs always run the full scheme. Branch protection needs only the `CI / result` check.
`codeql.yml` runs CodeQL for Swift on pushes to `develop`/`master`, weekly, and on demand.

## Branching

GitFlow: `master` holds released, tagged versions; `develop` is the integration branch;
`feature/<issue>-<slug>` branches open pull requests into `develop`; `release/x.y.z` branches merge
to `master` with a tag and back into `develop`. See [CONTRIBUTING.md](CONTRIBUTING.md).

## VoxFlow 1.x

The previous implementation (.NET 9, Mac Catalyst, pyannote speaker labeling) is archived on the
[`v1`](https://github.com/artemsemdev/VoxFlow/tree/v1) branch and tag `v1.0.0-final`. It is not
maintained; speaker labeling, Intel Macs and Mac Catalyst are out of scope for 2.x.

## License

See [LICENSE](LICENSE).
