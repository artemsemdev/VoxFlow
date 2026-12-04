import XCTest

final class StoreLaunchTests: XCTestCase {
    @MainActor
    func testSharedAppLaunchesWithStorePermissionScope() {
        continueAfterFailure = false
        // Only launch the ad-hoc app in its separate sandbox. Seed command-line defaults for a
        // repeatable welcome screen and leave the macOS permission state alone.
        let app = XCUIApplication(bundleIdentifier: "dev.artemsem.voxflow.store.ci")
        app.launchArguments = ["-voxflow.onboarding.completed", "0", "-voxflow.onboarding.step", "0"]
        app.launch()

        let setup = app.buttons["Set up dictation"]
        XCTAssertTrue(setup.waitForExistence(timeout: 15))
        setup.click()
        XCTAssertTrue(app.staticTexts["Voice input, entirely local"].waitForExistence(timeout: 10))
        XCTAssertTrue(app.staticTexts["Microphone"].exists)
        XCTAssertFalse(app.buttons["Open System Settings…"].exists)
    }
}
