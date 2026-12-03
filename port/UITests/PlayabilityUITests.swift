import XCTest

/// Drives the port the way a player does.
///
/// The test taps through the whole loop of the strategic layer: pick a
/// faction on the start screen, tap a general on the map, tap a city it can
/// reach and end the turn.  Everything it asserts is read back from the app
/// (accessibility identifiers and values), so it proves that the game is
/// actually playable with taps — not that the code compiles.
final class PlayabilityUITests: XCTestCase {

    private var app: XCUIApplication!

    override func setUp() {
        super.setUp()
        continueAfterFailure = false
        app = XCUIApplication()
        // A fresh install every time: the game otherwise restores the save
        // from the last run and the start screen is skipped.
        app.launchArguments += ["-sango2.reset", "YES"]
        app.launch()
    }

    /// Tap a marker.
    ///
    /// The map is zoomed out, so a marker is only a few points across and
    /// XCUITest refuses to tap it ("not hittable").  Tapping its centre by
    /// coordinate works anyway — that is exactly what a finger does.
    private func tap(_ element: XCUIElement) {
        if element.isHittable {
            element.tap()
        } else {
            element.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        }
    }

    func testPickFactionSelectGeneralMoveAndEndTurn() {
        // 1. The start screen lists the factions of the scenario.
        let faction = app.staticTexts["何進"]
        XCTAssertTrue(faction.waitForExistence(timeout: 60),
                      "the faction picker did not appear")
        faction.tap()

        // 2. The map is up and says whose turn it is.
        let status = app.staticTexts["status"]
        XCTAssertTrue(status.waitForExistence(timeout: 60), "the map did not appear")
        XCTAssertTrue(status.label.contains("第 1 回合"),
                      "unexpected status line: \(status.label)")

        // 3. Tap one of our generals on the map.
        let general = app.buttons
            .matching(NSPredicate(format: "identifier BEGINSWITH %@", "general-player-"))
            .firstMatch
        XCTAssertTrue(general.waitForExistence(timeout: 30),
                      "none of our generals is on the map")
        let startCity = general.value as? String
        XCTAssertTrue(startCity?.hasPrefix("city:") == true,
                      "the general does not report its city: \(startCity ?? "nil")")
        tap(general)
        XCTAssertTrue(status.label.contains("已選"),
                      "the general was not selected: \(status.label)")

        // 4. The cities it can reach are marked; take one that is not
        //    hostile, so the test does not depend on the dice of a battle.
        let target = app.buttons
            .matching(NSPredicate(format: "value == %@", "reachable-safe"))
            .firstMatch
        XCTAssertTrue(target.waitForExistence(timeout: 30),
                      "no reachable city was marked")
        let targetName = String(target.identifier.dropFirst("city-".count))
        tap(target)

        // What did the app do with the tap?  The city sheet, a message or a
        // move — the status line and the log in the CI output say which.
        Thread.sleep(forTimeInterval: 3)
        print("[test] after city tap: status=\(status.label) sheets=\(app.sheets.count) "
              + "alerts=\(app.alerts.count) buttons=\(app.buttons.count)")

        // 5. The general walked there: it stands in another city now.
        let moved = NSPredicate(format: "value != %@", startCity!)
        expectation(for: moved, evaluatedWith: general)
        waitForExpectations(timeout: 60)
        XCTAssertNotEqual(general.value as? String, startCity,
                          "the general did not move to \(targetName)")

        // Capturing a city pops up a message; dismiss it.
        let ok = app.alerts.buttons["好"]
        if ok.waitForExistence(timeout: 10) {
            ok.tap()
        }

        // 6. Ending the turn lets the other factions move and starts turn 2.
        app.buttons["end-turn"].tap()
        XCTAssertTrue(status.label.contains("第 2 回合"),
                      "the turn did not advance: \(status.label)")
    }
}
