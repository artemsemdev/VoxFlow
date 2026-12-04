import AppKit
import ApplicationServices
import AVFoundation
import VoxFlowCore

enum PermissionState: Sendable, Equatable {
    case notDetermined, granted, denied, restricted

    static let deniedMessage = "Microphone access is off."
    static let restrictedMessage = "This Mac restricts microphone access. Contact your administrator."
    static let settingsPath = "System Settings → Privacy & Security → Microphone"

    var captureError: MicrophoneError? {
        switch self {
        case .granted: nil
        case .notDetermined, .denied: .accessDenied
        case .restricted: .accessRestricted
        }
    }
}

protocol PermissionChecking: Sendable {
    func microphone() -> PermissionState
    func requestMicrophone() async -> PermissionState
    func accessibilityTrusted(prompt: Bool) -> Bool
    @MainActor func openMicrophoneSettings()
    func openAccessibilitySettings()
}

struct SystemPermissions: PermissionChecking {
    private static let microphoneRequest = MicrophonePermissionRequest()

    func microphone() -> PermissionState {
        switch AVCaptureDevice.authorizationStatus(for: .audio) {
        case .authorized: .granted
        case .notDetermined: .notDetermined
        case .denied: .denied
        case .restricted: .restricted
        @unknown default: .restricted
        }
    }

    func requestMicrophone() async -> PermissionState {
        await Self.microphoneRequest.resolve(current: microphone)
    }
    func accessibilityTrusted(prompt: Bool) -> Bool {
        #if APP_STORE
        false
        #else
        AXIsProcessTrustedWithOptions(["AXTrustedCheckOptionPrompt": prompt] as CFDictionary)
        #endif
    }
    @MainActor func openMicrophoneSettings() {
        let url = URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_Microphone")
        if let url, NSWorkspace.shared.open(url) { return }

        let alert = NSAlert()
        alert.messageText = "Open Microphone Settings"
        alert.informativeText = "Go to \(PermissionState.settingsPath) and turn on VoxFlow."
        if let window = NSApp.keyWindow {
            alert.beginSheetModal(for: window)
        } else {
            alert.runModal()
        }
    }
    func openAccessibilitySettings() {
        #if !APP_STORE
        open("x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility")
        #endif
    }
    private func open(_ s: String) { if let url = URL(string: s) { NSWorkspace.shared.open(url) } }
}

/// One native dialog can serve concurrent requests from first-run setup, shortcuts and Audio settings.
private actor MicrophonePermissionRequest {
    private var pending: Task<PermissionState, Never>?

    func resolve(current: @escaping @Sendable () -> PermissionState) async -> PermissionState {
        if let pending { return await pending.value }
        let state = current()
        guard state == .notDetermined else { return state }
        let task = Task {
            _ = await AVCaptureDevice.requestAccess(for: .audio)
            return current()
        }
        pending = task
        defer { pending = nil }
        return await task.value
    }
}
