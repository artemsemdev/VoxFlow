import Foundation
import VoxFlowCore

/// The five onboarding screens (design ONB-01…05); ONB-02a (Accessibility denied) is a branch of
/// `.permissions`, not its own case — see `OnboardingViewModel.showsAccessibilityDenied`.
enum OnboardingStep: Int, CaseIterable, Sendable, Equatable {
    case welcome, permissions, hotkey, model, tryIt
}

/// Onboarding's persisted progress: which step to resume at (a relaunch mid-flow reopens where it
/// left off), whether the flow ever finished (gates `AppDelegate`'s first-launch routing), and
/// whether the user chose the clipboard fallback after Accessibility was denied (ONB-02a) — read
/// again wherever dictation decides whether it can type directly or only copy to the clipboard.
@Observable @MainActor
final class OnboardingState {
    enum LaunchRoute { case onboarding, files, home }

    enum Keys {
        static let step = "onboarding.step"
        static let completed = "onboarding.completed"
        static let dictationDeferred = "onboarding.dictationDeferred"
        static let clipboardFallback = "onboarding.clipboardFallback"
        static let hintShown = "onboarding.hintShown"
    }

    private let store: any KeyValueStore

    var step: OnboardingStep { didSet { store.set(String(step.rawValue), forKey: Keys.step) } }
    var completed: Bool { didSet { store.set(completed ? "1" : "0", forKey: Keys.completed) } }
    var dictationDeferred: Bool { didSet { store.set(dictationDeferred ? "1" : "0", forKey: Keys.dictationDeferred) } }

    var launchRoute: LaunchRoute {
        if completed { return .home }
        return dictationDeferred ? .files : .onboarding
    }

    /// MB-00: whether the "VoxFlow lives here" menu bar hint (design page 4) has already been shown
    /// once — `MenuBarServices.showHintIfNeeded()` reads this; `OnboardingViewModel.finish()`'s
    /// `onFinished` hook is what actually triggers a *first* show.
    var hintShown: Bool { didSet { store.set(hintShown ? "1" : "0", forKey: Keys.hintShown) } }
    /// M-8: read only by `OnboardingViewModel.canContinue` — it gates leaving ONB-02a with
    /// Accessibility ungranted, nothing more. `AccessibilityTextInserter` decides for itself, at
    /// insertion time, whether to fall back to the clipboard (by actually checking Accessibility
    /// trust), so this flag does not also gate that; treat it as informational, not a dictation
    /// behaviour switch.
    var accessibilitySkipped: Bool { didSet { store.set(accessibilitySkipped ? "1" : "0", forKey: Keys.clipboardFallback) } }

    init(store: any KeyValueStore) {
        self.store = store
        step = store.string(forKey: Keys.step).flatMap { Int($0) }.flatMap(OnboardingStep.init(rawValue:)) ?? .welcome
        completed = store.string(forKey: Keys.completed) == "1"
        dictationDeferred = store.string(forKey: Keys.dictationDeferred) == "1"
        accessibilitySkipped = store.string(forKey: Keys.clipboardFallback) == "1"
        hintShown = store.string(forKey: Keys.hintShown) == "1"
    }
}
