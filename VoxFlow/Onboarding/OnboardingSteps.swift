import AppKit
import SwiftUI
import VoxFlowDictation

/// ONB-01 "Speak. It types." — icon, title, body, three on-device chips.
struct WelcomeStepView: View {
    var body: some View {
        VStack(spacing: 22) {
            appIcon
            VStack(spacing: 10) {
                Text("Speak. It types.")
                    .font(.system(size: 34, weight: .bold))
                Text(AppScopeCopy.welcome)
                    .font(.system(size: 14))
                    .foregroundStyle(.secondary)
                    .multilineTextAlignment(.center)
                    .frame(maxWidth: 440)
            }
            HStack(spacing: 20) {
                chip("On-device models")
                chip("Works offline")
                chip("No account")
            }
        }
    }

    private var appIcon: some View {
        ZStack {
            RoundedRectangle(cornerRadius: 22, style: .continuous)
                .fill(LinearGradient(colors: [Color(red: 0.31, green: 0.58, blue: 1), Color(red: 0.02, green: 0.32, blue: 0.96)],
                                     startPoint: .top, endPoint: .bottom))
            HStack(spacing: 6) {
                waveBar(height: 20)
                waveBar(height: 38)
                waveBar(height: 20)
            }
        }
        .frame(width: 88, height: 88)
    }

    private func waveBar(height: CGFloat) -> some View {
        Capsule().fill(Color.white).frame(width: 7, height: height)
    }

    private func chip(_ text: String) -> some View {
        HStack(spacing: 6) {
            Circle().fill(Palette.onDevice).frame(width: 6, height: 6)
            Text(text).font(.system(size: 12)).foregroundStyle(.secondary)
        }
    }
}

/// ONB-02 "Two permissions, both local" and its ONB-02a Accessibility-denied branch.
struct PermissionsStepView: View {
    let viewModel: OnboardingViewModel

    var body: some View {
        VStack(spacing: 16) {
            VStack(spacing: 6) {
                Text(viewModel.requiresAccessibility ? "Two permissions, both local" : "Voice input, entirely local").font(.system(size: 24, weight: .bold))
                Text(viewModel.requiresAccessibility ? "macOS asks for these; VoxFlow uses them only on this Mac." : "Allow the microphone to dictate inside VoxFlow.")
                    .font(.system(size: 13)).foregroundStyle(.secondary)
            }
            VStack(spacing: 0) {
                microphoneRow
                Divider().padding(.leading, 60)
                accessibilityRow
            }
            .background(.background.secondary, in: RoundedRectangle(cornerRadius: 12, style: .continuous))
            .overlay(RoundedRectangle(cornerRadius: 12, style: .continuous).stroke(Color.primary.opacity(0.06)))

            if viewModel.showsAccessibilityDenied {
                whyThisPermission
            }
        }
        .frame(maxWidth: 480)
    }

    private var microphoneRow: some View {
        HStack(spacing: 14) {
            rowIcon("mic.fill", color: .accentColor)
            VStack(alignment: .leading, spacing: 2) {
                Text("Microphone").font(.system(size: 13, weight: .semibold))
                Text("To hear you. Audio never leaves memory.")
                    .font(.system(size: 12)).foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
            }
            Spacer()
            switch viewModel.microphone {
            case .granted:
                grantedLabel
            case .denied:
                Text(PermissionState.deniedMessage)
                    .font(.caption)
                    .foregroundStyle(.secondary)
            case .restricted:
                Text(PermissionState.restrictedMessage)
                    .font(.caption)
                    .foregroundStyle(.secondary)
            case .notDetermined:
                Button("Allow Microphone") { Task { await viewModel.requestMicrophone() } }
                    .buttonStyle(.borderedProminent)
                    .controlSize(.small)
                    .disabled(viewModel.isRequestingMicrophone)
            }
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 14)
    }

    private var accessibilityRow: some View {
        HStack(spacing: 14) {
            rowIcon("keyboard", color: viewModel.showsAccessibilityDenied ? .orange : .accentColor)
            VStack(alignment: .leading, spacing: 2) {
                Text(!viewModel.requiresAccessibility ? "Text input in VoxFlow" : viewModel.showsAccessibilityDenied ? "Accessibility — not granted" : "Accessibility")
                    .font(.system(size: 13, weight: .semibold))
                    .foregroundStyle(viewModel.showsAccessibilityDenied ? .orange : .primary)
                if !viewModel.requiresAccessibility {
                    Text("Dictate in VoxFlow, then copy the result wherever you need it.")
                        .font(.system(size: 12)).foregroundStyle(.secondary)
                        .fixedSize(horizontal: false, vertical: true)
                } else if viewModel.showsAccessibilityDenied {
                    Text("Without it VoxFlow can't type for you. It will copy text to the clipboard instead.")
                        .font(.system(size: 12)).foregroundStyle(.secondary)
                        .fixedSize(horizontal: false, vertical: true)
                } else {
                    Text("To type into whichever app you're using.")
                        .font(.system(size: 12)).foregroundStyle(.secondary)
                        .fixedSize(horizontal: false, vertical: true)
                    // Only while still asking — once granted this is a how-to-grant instruction with
                    // nothing left to instruct, so it drops out alongside the "Open System Settings…"
                    // button (both replaced by the green "Granted" label).
                    if !viewModel.accessibilityGranted {
                        Text("System Settings → Privacy & Security → Accessibility → enable VoxFlow.")
                            .font(.system(size: 11)).foregroundStyle(.secondary.opacity(0.85))
                            .fixedSize(horizontal: false, vertical: true)
                    }
                }
            }
            Spacer()
            if !viewModel.requiresAccessibility {
                Label("Ready", systemImage: "checkmark.circle.fill").font(.caption).foregroundStyle(.green)
            } else if viewModel.accessibilityGranted {
                grantedLabel
            } else if viewModel.showsAccessibilityDenied {
                Button("Try again") { viewModel.tryAgainAccessibility() }
                    .buttonStyle(.borderedProminent)
                    .controlSize(.small)
            } else {
                Button("Open System Settings…") { viewModel.openAccessibilitySettings() }
                    .buttonStyle(.bordered)
                    .controlSize(.small)
            }
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 14)
        .background(viewModel.showsAccessibilityDenied ? Color.orange.opacity(0.14) : Color.clear)
    }

    private var whyThisPermission: some View {
        (Text("Why this permission?  ").fontWeight(.semibold)
         + Text("Accessibility is how macOS lets an app insert text into another app's field. VoxFlow reads nothing from your screen — only writes what you dictated."))
            .font(.system(size: 12))
            .foregroundStyle(.secondary)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(14)
            .background(Color.primary.opacity(0.04), in: RoundedRectangle(cornerRadius: 10, style: .continuous))
    }

    private var grantedLabel: some View {
        HStack(spacing: 5) {
            Circle().fill(Palette.onDevice).frame(width: 6, height: 6)
            Text("Granted").font(.system(size: 12, weight: .medium)).foregroundStyle(Palette.onDevice)
        }
    }

    private func rowIcon(_ systemName: String, color: Color) -> some View {
        RoundedRectangle(cornerRadius: 8, style: .continuous)
            .fill(color.opacity(0.15))
            .frame(width: 32, height: 32)
            .overlay(Image(systemName: systemName).font(.system(size: 14)).foregroundStyle(color))
    }
}

/// ONB-03 "How do you want to start?" — two selectable hotkey-mode cards.
struct HotkeyStepView: View {
    let viewModel: OnboardingViewModel
    @State private var fnWarningState: FnSystemActionWarningState
    let openKeyboard: @MainActor () -> Void

    init(
        viewModel: OnboardingViewModel,
        fnWarningState: FnSystemActionWarningState = FnSystemActionWarningState(),
        openKeyboard: @escaping @MainActor () -> Void = FnSystemActionWarning.openKeyboardSettings
    ) {
        self.viewModel = viewModel
        _fnWarningState = State(initialValue: fnWarningState)
        self.openKeyboard = openKeyboard
    }

    var body: some View {
        VStack(spacing: 18) {
            VStack(spacing: 6) {
                Text("How do you want to start?").font(.system(size: 24, weight: .bold))
                Text(viewModel.hotkeyStepSubtitle)
                    .font(.system(size: 13)).foregroundStyle(.secondary)
            }
            HStack(spacing: 16) {
                modeCard(mode: .pushToTalk, title: "Push-to-talk")
                modeCard(mode: .handsFree, title: "Hands-free")
            }
            if viewModel.showsFnSystemActionWarning {
                FnSystemActionWarning(state: fnWarningState, openKeyboard: openKeyboard)
            }
        }
        .frame(maxWidth: 560)
    }

    private func modeCard(mode: HotkeyMode, title: String) -> some View {
        let selected = viewModel.hotkeyMode == mode
        return VStack(alignment: .leading, spacing: 12) {
            HStack(spacing: 6) {
                ForEach(Array(viewModel.hotkeyKeycaps(for: mode).enumerated()), id: \.offset) { _, cap in keycap(cap) }
            }
            Text(title).font(.system(size: 15, weight: .semibold))
            Text(viewModel.hotkeyDescription(for: mode)).font(.system(size: 12)).foregroundStyle(.secondary)
        }
        .padding(16)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(.background.secondary, in: RoundedRectangle(cornerRadius: 12, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 12, style: .continuous)
            .stroke(selected ? Color.accentColor : Color.primary.opacity(0.08), lineWidth: selected ? 2 : 1))
        .contentShape(Rectangle())
        .onTapGesture { viewModel.choose(mode) }
    }

    private func keycap(_ text: String) -> some View {
        Text(text)
            .font(.system(size: 11, weight: .medium))
            .padding(.horizontal, 7)
            .padding(.vertical, 4)
            .background(
                RoundedRectangle(cornerRadius: 5).fill(Color.primary.opacity(0.06))
                    .overlay(RoundedRectangle(cornerRadius: 5).stroke(Color.primary.opacity(0.15), lineWidth: 1))
            )
    }
}

/// ONB-05 "You're set. Try it." — scratchpad, result chip, and the closing "never left this Mac" line.
struct TryItStepView: View {
    let viewModel: OnboardingViewModel
    @State private var scratchpad = ""
    /// Accessibility insertion types into whatever's focused in the frontmost app — without this the
    /// scratchpad is never first responder just by appearing, and the dictated text has nowhere to
    /// land (B-3).
    @FocusState private var scratchpadFocused: Bool
    @State private var focusRequestID: UUID?

    var body: some View {
        VStack(spacing: 16) {
            ZStack {
                Circle().fill(Palette.onDevice).frame(width: 56, height: 56)
                Image(systemName: "checkmark").font(.system(size: 22, weight: .bold)).foregroundStyle(.white)
            }
            VStack(spacing: 6) {
                Text("You're set. Try it.").font(.system(size: 24, weight: .bold))
                Text(viewModel.tryItInstruction)
                    .foregroundStyle(.secondary)
                    .font(.system(size: 13))
            }
            TextEditor(text: $scratchpad)
                .font(.system(size: 13))
                .scrollContentBackground(.hidden)
                .focused($scratchpadFocused)
                .padding(10)
                .frame(height: 96)
                .background(Color(nsColor: .textBackgroundColor), in: RoundedRectangle(cornerRadius: 8, style: .continuous))
                .overlay(RoundedRectangle(cornerRadius: 8, style: .continuous).stroke(Color.accentColor.opacity(0.55), lineWidth: 1.5))
                .frame(maxWidth: 500)

            if let result = viewModel.tryItResult {
                Text(result)
                    .font(.system(size: 12, weight: .medium))
                    .foregroundStyle(.white)
                    .padding(.horizontal, 12)
                    .padding(.vertical, 7)
                    .background(Capsule().fill(Palette.hudBackground))
            }

            Text("That never left this Mac. Neither will anything else.")
                .font(.system(size: 11)).foregroundStyle(.secondary)
        }
        .onAppear {
            viewModel.beginTryIt()
            let requestID = UUID()
            focusRequestID = requestID
            // Window activation opens an AppKit transaction. Run it after SwiftUI's appearance
            // commit, and only for the owning scene (previews/offscreen renders have no such window).
            RunLoop.main.perform(inModes: [.default]) {
                // This callback runs exclusively on the main run loop, hence on MainActor's thread.
                MainActor.assumeIsolated {
                    guard focusRequestID == requestID,
                          let window = NSApp.windows.first(where: { $0.identifier?.rawValue == OnboardingWindowID.onboarding }) else { return }
                    focusRequestID = nil
                    window.makeKeyAndOrderFront(nil)
                    NSApp.activate()
                    scratchpadFocused = true
                }
            }
        }
        .onDisappear {
            focusRequestID = nil
            viewModel.endTryIt()
        }
    }
}
