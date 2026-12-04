import Foundation
import Synchronization
import Testing
import VoxFlowCore
import VoxFlowDictation
import VoxFlowModels
import VoxFlowTestSupport
@testable import VoxFlow

@Suite("PreflightBuilder")
struct PreflightBuilderTests {
    func builder(app: FrontmostApp = FrontmostApp(name: "Mail", bundleID: "com.apple.mail"), secure: Bool = false,
                 mic: PermissionState = .granted, requestResult: PermissionState = .granted,
                 readiness: ModelReadiness = .loaded, excluded: [String] = ["com.1password.1password"]) async
        -> (PreflightBuilder, FakePermissions, Counter, CapturedApps, CapturedApps) {
        let permissions = FakePermissions(microphone: mic, requestResult: requestResult, accessibility: true)
        let loader = FakeModelReadiness(readiness)
        let captured = Counter()
        let capturedApps = CapturedApps()
        let frontmostCaptured = CapturedApps()
        let builder = PreflightBuilder(frontmost: FakeFrontmost(app: app, secure: secure), permissions: permissions,
                                       readiness: { await loader.readiness() },
                                       settings: DictationSettingsSnapshot(excludedBundleIDs: excluded, keepHistory: true, options: TranscriptionOptions()),
                                       captureFocus: { app in
                                           captured.withLock { $0 += 1 }
                                           capturedApps.withLock { $0.append(app) }
                                       },
                                       onFrontmostCaptured: { app in frontmostCaptured.withLock { $0.append(app) } })
        return (builder, permissions, captured, capturedApps, frontmostCaptured)
    }

    @Test("happy path: everything granted, model loaded, focus captured once with the frontmost app preflight validated")
    func happy() async {
        let (b, _, captured, capturedApps, frontmostCaptured) = await builder()
        let p = await b.preflight()
        #expect(p == Preflight(excludedApp: nil, secureInput: false, microphone: .granted, model: .loaded))
        #expect(captured.withLock { $0 } == 1)
        // I-5: the captured app is the one `preflight()` already read and cleared through the
        // exclusion check — not re-read from `NSWorkspace` inside the inserter.
        #expect(capturedApps.withLock { $0 } == [FrontmostApp(name: "Mail", bundleID: "com.apple.mail")])
        // `onFrontmostCaptured` fires on the clean path with the same app `captureFocus` saw.
        #expect(frontmostCaptured.withLock { $0 } == [FrontmostApp(name: "Mail", bundleID: "com.apple.mail")])
    }

    @Test("excluded app and secure input gate before permissions; focus is not captured")
    func gates() async {
        let (a, _, capA, _, frontmostA) = await builder(app: FrontmostApp(name: "1Password", bundleID: "com.1password.1password"))
        #expect(await a.preflight().excludedApp == "1Password")
        #expect(capA.withLock { $0 } == 0)
        #expect(frontmostA.withLock { $0 } == [])
        let (s, _, _, _, frontmostS) = await builder(secure: true)
        #expect(await s.preflight().secureInput)
        #expect(frontmostS.withLock { $0 } == [])
    }

    @Test("preflight never prompts, including when a previously granted microphone needs permission again")
    func microphone() async {
        let (b, perms, cap, _, _) = await builder(mic: .notDetermined, requestResult: .granted)
        #expect(await b.preflight().microphone == .denied)
        #expect(perms.requests == 0)
        #expect(cap.withLock { $0 } == 0)
        let (d, _, capD, _, _) = await builder(mic: .denied)
        #expect(await d.preflight().microphone == .denied)
        #expect(capD.withLock { $0 } == 0)
        let (r, restricted, capR, _, _) = await builder(mic: .restricted)
        #expect(await r.preflight().microphone == .restricted)
        #expect(restricted.requests == 0 && capR.withLock { $0 } == 0)
    }

    @Test("privacy is rechecked after suspended readiness without retargeting the original app",
          arguments: ["unchanged", "allowed", "excluded", "secure"])
    func focusChangesDuringReadiness(change: String) async {
        let original = FrontmostApp(name: "Mail", bundleID: "com.apple.mail")
        let current = MutablePreflightFocus(original)
        let entered = Gate(), resume = Gate()
        let captured = CapturedApps(), metadata = CapturedApps()
        let builder = PreflightBuilder(frontmost: current,
            permissions: FakePermissions(microphone: .granted, requestResult: .granted, accessibility: true),
            readiness: { await entered.open(); await resume.wait(); return .loaded },
            settings: DictationSettingsSnapshot(excludedBundleIDs: ["excluded.app"], keepHistory: true,
                                                options: TranscriptionOptions()),
            captureFocus: { app in captured.withLock { $0.append(app) } },
            onFrontmostCaptured: { app in metadata.withLock { $0.append(app) } })
        let pending = Task { await builder.preflight() }
        await entered.wait()
        switch change {
        case "allowed": current.set(FrontmostApp(name: "Notes", bundleID: "com.apple.Notes"))
        case "excluded": current.set(FrontmostApp(name: "Secret", bundleID: "excluded.app"))
        case "secure": current.set(original, secure: true)
        default: break
        }
        await resume.open()
        let result = await pending.value
        let blocked = change == "excluded" || change == "secure"
        #expect(result.excludedApp == (change == "excluded" ? "Secret" : nil))
        #expect(result.secureInput == (change == "secure"))
        #expect(captured.withLock { $0 } == (blocked ? [] : [original]))
        #expect(metadata.withLock { $0 } == (blocked ? [] : [original]))
    }

    @Test("In-app capture rejects foreign focus before and after readiness", arguments: [false, true])
    func inAppScope(changesDuringReadiness: Bool) async {
        let own = FrontmostApp(name: "VoxFlow", bundleID: "test", processID: 42)
        let other = FrontmostApp(name: "Other", bundleID: "other", processID: 43)
        let focus = MutablePreflightFocus(changesDuringReadiness ? own : other)
        let permissions = FakePermissions(microphone: .granted, requestResult: .granted, accessibility: false)
        let captures = Counter(), loads = Counter()
        let builder = PreflightBuilder(frontmost: focus, permissions: permissions,
            readiness: { loads.withLock { $0 += 1 }; focus.set(other); return .loaded },
            settings: DictationSettingsSnapshot(excludedBundleIDs: [], keepHistory: true, options: TranscriptionOptions()),
            allowedProcessID: 42,
            captureFocus: { _ in captures.withLock { $0 += 1 } })
        #expect(await builder.preflight().excludedApp == "Other")
        #expect(captures.withLock { $0 } == 0)
        #expect(loads.withLock { $0 } == (changesDuringReadiness ? 1 : 0))
        #expect(permissions.requests == 0)
    }

    @Test("model readiness is passed through")
    func model() async {
        let (b, _, cap, _, _) = await builder(readiness: .notInstalled(sizeBytes: 1_624_555_275))
        #expect(await b.preflight().model == .notInstalled(sizeBytes: 1_624_555_275))
        #expect(cap.withLock { $0 } == 0)
    }
}

struct FakeFrontmost: FrontmostAppProviding {
    let app: FrontmostApp; let secure: Bool
    func frontmostApp() -> FrontmostApp { app }
    func secureInputEnabled() -> Bool { secure }
}

actor FakeModelReadiness {
    let value: ModelReadiness
    init(_ value: ModelReadiness) { self.value = value }
    func readiness() -> ModelReadiness { value }
}

/// `Mutex<Int>` can't sit inside a tuple (`Mutex` is `~Copyable`, and Swift doesn't yet support
/// noncopyable tuple elements) — this forwards to one so the helper below can still return a plain
/// tuple, keeping `withLock` call sites identical to using a `Mutex` directly.
final class Counter: Sendable {
    private let box = Mutex(0)
    func withLock<T>(_ body: (inout Int) throws -> sending T) rethrows -> sending T { try box.withLock(body) }
}

/// Same `Mutex`-forwarding shape as `Counter` — records which `FrontmostApp` each `captureFocus` call
/// received, so I-5 ("the inserter gets the app preflight already validated") is provable.
final class CapturedApps: Sendable {
    private let box = Mutex<[FrontmostApp]>([])
    func withLock<T>(_ body: (inout [FrontmostApp]) throws -> sending T) rethrows -> sending T { try box.withLock(body) }
}

private final class MutablePreflightFocus: FrontmostAppProviding {
    private let value: Mutex<(FrontmostApp, Bool)>
    init(_ app: FrontmostApp) { value = Mutex((app, false)) }
    func set(_ app: FrontmostApp, secure: Bool = false) { value.withLock { $0 = (app, secure) } }
    func frontmostApp() -> FrontmostApp { value.withLock { $0.0 } }
    func secureInputEnabled() -> Bool { value.withLock { $0.1 } }
}
