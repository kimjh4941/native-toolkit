//
//  UpgradeUITests.swift
//  MacLibraryExampleUITests
//
//  The upgrade test from the 1.x sample (1.14.0) to 2.0.0 (artifact/topics/macos-c-abi/designs/
//  2026-12-05-macos-c-abi-upgrade-test-design.md, 5.2〜5.5). Each group is two tests: the 1.x half, then the 2.0.0
//  half after the script replaced the placed app. Only `scripts/test_mac.sh --upgrade` runs them, one at a time,
//  naming the step in `NTK_UPGRADE_STEP`; any other run skips them (and the ordinary plan excludes them as
//  `scriptOnly`). No half calls `NotificationCleanup`: what 1.x left with the OS is what the 2.0.0 half checks.
//  The 1.x halves press the steps of their table (`LegacySteps`), which also holds the texts they expect.
//

import XCTest
import Foundation

final class UpgradeUITests: SampleUITestCase {

    private static let tenSecondBanner: TimeInterval = 25
    /// The banner hides itself after about 5 seconds once the pointer is off it.
    private static let bannerGone: TimeInterval = 20
    private static let promptTimeout: TimeInterval = 10
    private static let wakeTimeout: TimeInterval = 15
    private static let setupText = "installDelegate=installed events=added"

    // MARK: - Group A: lists, cancel, remove and the permission

    @MainActor
    func testUA1_legacySchedulesAndShows() throws {
        try UpgradeStep.ua1.enter()
        let token = try notificationToken()
        let settings = try ncSettingsToken()
        let legacy = try startLegacy(token, .ua1)
        let center = NotificationCenterUI(legacy.sample, token)
        try readInitialState(legacy)
        try requestPermission(legacy, center, settings)
        try legacy.run(.showTimeInterval, quiet: false)
        let pressed = try NotificationScreen.lastClickTime(of: legacy.sample)
        let root = try center.waitForRoot(.tenSeconds,
                                          timeout: NotificationScreen.timeLeft(since: pressed, total: Self.tenSecondBanner))
        try legacy.hoverOnLegacyResult()
        try center.waitRootGone(root, timeout: Self.bannerGone)
        try legacy.run(.getDelivered)
        try legacy.scheduleCalendarInWindow()
        try legacy.run(.getScheduled, quiet: false)
        try legacy.expectAllStepsDone()
    }

    @MainActor
    func testUA2_upgradedListsCancelsAndRemoves() throws {
        try UpgradeStep.ua2.enter()
        let timing = try upgradedTiming()
        let token = try notificationToken()
        let (sample, screen) = try startUpgraded(timing, printingCopy: true)
        XCTAssertEqual(try screen.run(.authorizationStatus, quiet: false), ok("[authorizationStatus] authorized"))
        let delivered = try requireLegacyRequest(screen)
        XCTAssertTrue(delivered.hasExactly([SampleNotification.notificationId]), "delivered: \(delivered.ids)")
        XCTAssertEqual(try screen.run(.cancelScheduledById, quiet: false),
                       ok("[cancelScheduled] id=\(SampleNotification.scheduledId)"))
        try screen.pollList(.getScheduled, quiet: false) { $0.count == 0 }
        try timing.requireBeforeFire("the cancel", label: "cancel")
        XCTAssertEqual(try screen.run(.removeDeliveredById, quiet: false),
                       ok("[removeDelivered] id=\(SampleNotification.notificationId)"))
        try screen.pollList(.getDelivered, quiet: false) { $0.count == 0 }
        let center = NotificationCenterUI(sample, token)
        try center.expectNoRoot(.scheduledCalendar, until: timing.quietDeadline)
        try screen.expectDelivered(librarySequence: 0, hostEvent: "-", hostPresented: "-", at: "the end")
        XCTAssertEqual(try sample.lastEventLaunch(), "-")
    }

    // MARK: - Group B: the 1.x request wakes the stopped 2.0.0

    @MainActor
    func testUB1_legacySchedulesForTheUpgrade() throws {
        try UpgradeStep.ub1.enter()
        let token = try notificationToken()
        let settings = try ncSettingsToken()
        let legacy = try startLegacy(token, .ub1)
        let center = NotificationCenterUI(legacy.sample, token)
        try readInitialState(legacy)
        try requestPermission(legacy, center, settings)
        try legacy.scheduleCalendarInWindow()
        try legacy.run(.getScheduled, quiet: false)
        try legacy.expectAllStepsDone()
    }

    @MainActor
    func testUB2_upgradedLaunchesFromTheLegacyBanner() throws {
        try UpgradeStep.ub2.enter()
        let timing = try upgradedTiming()
        let token = try notificationToken()
        let coldToken = try coldStartToken()
        let (sample, screen) = try startUpgraded(timing, printingCopy: false)
        let first = try sample.launchCopy()
        XCTAssertEqual(first, try UpgradeStep.expectedCopy(), "the 2.0.0 sample is not the placed copy")
        try requireLegacyRequest(screen)
        let stopped = try sample.terminateForColdStart(coldToken)
        try timing.requireBeforeFire("the stop", label: "stop", now: stopped)
        let center = NotificationCenterUI(sample, token)
        let root = try center.waitForRoot(.scheduledCalendar, timeout: Self.left(until: timing.rootDeadline))
        try center.clickBody(root, sampleIs: .notRunning)
        try sample.adoptWokenProcess(coldToken, timeout: Self.wakeTimeout)
        try sample.open(.notification)
        let woken = try sample.launchCopy()
        UpgradeStep.printRunningCopy(woken)
        XCTAssertEqual(woken, first, "the woken sample is another copy")
        XCTAssertEqual(try sample.notificationSetup(), Self.setupText)
        let response = "#1 notificationId=\(SampleNotification.scheduledId) actionId=\(ExpectedEvent.defaultAction)"
        try screen.waitForHostValue("the responses", response) { try sample.hostEvent() }
        try screen.expectDelivered(librarySequence: 0, hostEvent: response, hostPresented: "-", at: "after the wake")
        XCTAssertEqual(try sample.lastEventLaunch(), "-")
        try screen.expectNoFurtherDelivery(librarySequence: 0, hostEvent: response, hostPresented: "-")
    }

    // MARK: - Group C: the 1.x category, fired in front of 2.0.0

    @MainActor
    func testUC1_legacyRegistersTheCategoryAndSchedules() throws {
        try UpgradeStep.uc1.enter()
        let token = try notificationToken()
        let settings = try ncSettingsToken()
        let legacy = try startLegacy(token, .uc1)
        let center = NotificationCenterUI(legacy.sample, token)
        try readInitialState(legacy)
        try requestPermission(legacy, center, settings)

        // The control: no category at the start (the reset removed the one 2.0.0 registers in the ordinary runs).
        try legacy.run(.showImmediate, quiet: false)
        let immediate = try center.waitForRoot(.immediate, timeout: SampleApp.elementTimeout)
        try center.expectNoOptions(immediate, for: 2, sampleIs: .foreground)
        try legacy.hoverOnLegacyResult()
        try center.waitRootGone(immediate, timeout: Self.bannerGone)
        try legacy.run(.removeAllDelivered)

        // The 1.x category works under 1.x.
        try legacy.run(.registerCategory)
        try legacy.run(.showTimeInterval, quiet: false)
        let pressed = try NotificationScreen.lastClickTime(of: legacy.sample)
        let root = try center.waitForRoot(.tenSeconds,
                                          timeout: NotificationScreen.timeLeft(since: pressed, total: Self.tenSecondBanner))
        try center.openOptions(root, sampleIs: .foreground)
        XCTAssertEqual(try center.menuItemCount(SampleNotification.openTitle), 1)
        XCTAssertEqual(try center.menuItemCount(SampleNotification.replyTitle), 1)
        try center.checkMenuItemWithoutPressing(SampleNotification.replyTitle, of: root, sampleIs: .foreground)
        try center.escapeMenu(of: root, anyItemTitle: SampleNotification.openTitle)
        try legacy.hoverOnLegacyResult()
        try center.waitRootGone(root, timeout: Self.bannerGone)
        try legacy.run(.removeAllDelivered)

        try legacy.scheduleCalendarInWindow()
        try legacy.run(.getScheduled, quiet: false)
        try legacy.expectAllStepsDone()
    }

    /// macOS 15: the reply through the 1.x category (UG-9).
    @MainActor
    func testUC2_upgradedRepliesThroughTheLegacyCategory() throws {
        try UpgradeStep.uc2.enter()
        try upgradedInFront(choosing: SampleNotification.replyTitle, actionId: SampleNotification.replyAction)
    }

    /// macOS 26: Open through the 1.x category (the reply of 26 is still deferred. UG-9).
    @MainActor
    func testUC2b_upgradedOpensThroughTheLegacyCategory() throws {
        try UpgradeStep.uc2b.enter()
        try upgradedInFront(choosing: SampleNotification.openTitle, actionId: SampleNotification.openAction)
    }

    // MARK: - Helpers

    private func ok(_ body: String) -> String {
        ResultLine.expected(success: true, body)
    }

    private static func left(until deadline: Date) -> TimeInterval {
        max(0.1, deadline.timeIntervalSinceNow)
    }

    /// The 1.x half's start: launch, the running copy is the placed one, the Notification screen by its card.
    private func startLegacy(_ token: NotificationToken, _ step: UpgradeStep) throws -> LegacySampleApp {
        let legacy = try LegacySampleApp(try launchSample(), token, step: step)
        try legacy.expectPlacedCopy(try UpgradeStep.expectedCopy())
        try legacy.openNotificationScreen()
        return legacy
    }

    /// The start the reset must have left (UG-10): not determined, nothing scheduled, nothing shown.
    private func readInitialState(_ legacy: LegacySampleApp) throws {
        try legacy.run(.authorizationStatus)
        try legacy.run(.getScheduled)
        try legacy.run(.getDelivered)
    }

    /// 1.x RequestPermission, answered Allow in the prompt (as NP1).
    private func requestPermission(_ legacy: LegacySampleApp, _ center: NotificationCenterUI,
                                   _ settings: NCSettingsToken) throws {
        try legacy.run(.requestPermission) {
            let prompt = try center.waitForPermissionPrompt(settings, timeout: Self.promptTimeout)
            try center.answerPermissionPrompt(prompt, allow: true, settings)
        }
    }

    /// The times of a 2.0.0 half, and that the script placed the app before the half began.
    private func upgradedTiming() throws -> UpgradeTiming {
        let started = Date()
        let timing = try UpgradeTiming.read()
        try timing.requireInstalled(before: started)
        return timing
    }

    /// The 2.0.0 half's start: launch, the Notification screen, the library's setup, (unless the half prints the woken
    /// copy instead) the running copy printed and checked, the start still before the fire (else a late start would
    /// look like a delivery), and nothing delivered yet.
    private func startUpgraded(_ timing: UpgradeTiming, printingCopy: Bool) throws -> (SampleApp, NotificationScreen) {
        let sample = try launchSample()
        try sample.open(.notification)
        let screen = NotificationScreen(sample)
        XCTAssertEqual(try sample.notificationSetup(), Self.setupText)
        if printingCopy {
            let copy = try sample.launchCopy()
            UpgradeStep.printRunningCopy(copy)
            XCTAssertEqual(copy, try UpgradeStep.expectedCopy(), "the 2.0.0 sample is not the placed copy")
        }
        try timing.requireBeforeFire("the start", label: "start")
        try screen.expectDelivered(librarySequence: 0, hostEvent: "-", hostPresented: "-", at: "the start")
        return (sample, screen)
    }

    /// The 1.x request is still scheduled (one read). When it is not, a request already shown means the half came
    /// too late (`upgradeTiming`), and otherwise the request was lost (a failure). Returns the shown list.
    @discardableResult
    private func requireLegacyRequest(_ screen: NotificationScreen) throws -> NotificationIDList {
        let scheduled = try screen.pollList(.getScheduled, maxPresses: 1, quiet: false) { _ in true }
        let delivered = try screen.pollList(.getDelivered, maxPresses: 1, quiet: false) { _ in true }
        if !scheduled.hasExactly([SampleNotification.scheduledId]) {
            if delivered.ids.contains(SampleNotification.scheduledId) {
                throw SampleUITestError(.precondition, "NTK-PRECONDITION:upgradeTiming the 1.x request fired before the 2.0.0 half read it")
            }
            throw SampleUITestError(.notificationList, "the 1.x request is neither scheduled nor shown: \(scheduled.ids)")
        }
        return delivered
    }

    /// UC2 and UC2b: 2.0.0 in front when the 1.x request fires; the delegate set before is asked to present it, and
    /// the 1.x category's item reaches that delegate. Before Open (UC2b) Finder is put in front, as N23, so that the
    /// sample in front afterwards is Open's doing; the reply (UC2) is pressed with the sample in front, and the sample
    /// is activated again after Return (the reply field takes the focus).
    @MainActor
    private func upgradedInFront(choosing title: String, actionId: String) throws {
        let timing = try upgradedTiming()
        let token = try notificationToken()
        let (sample, screen) = try startUpgraded(timing, printingCopy: true)
        XCTAssertEqual(try screen.run(.authorizationStatus, quiet: false), ok("[authorizationStatus] authorized"))
        try requireLegacyRequest(screen)
        try timing.requireBeforeFire("the reads", label: "reads")
        let center = NotificationCenterUI(sample, token)
        let root = try center.waitForRoot(.scheduledCalendar, timeout: Self.left(until: timing.rootDeadline))
        let presented = "#1 notificationIds=\(SampleNotification.scheduledId)"
        try screen.waitForHostValue("the presented notifications", presented) { try sample.hostPresented() }
        let opens = actionId == SampleNotification.openAction
        if opens {
            try FinderFront(token).bringToFront(behind: sample)
        }
        let state: SampleStateAtPress = opens ? .background : .foreground
        try center.openOptions(root, sampleIs: state)
        XCTAssertEqual(try center.menuItemCount(SampleNotification.openTitle), 1)
        XCTAssertEqual(try center.menuItemCount(SampleNotification.replyTitle), 1)
        try center.choose(title, of: root, sampleIs: state)
        if opens {
            try sample.waitForState(.runningForeground, timeout: SampleApp.elementTimeout, step: .notificationState)
            // XCUITest's state may be a stale foreground from before the press; AppKit must see it too (as N23).
            try SampleStateAtPress.waitForSampleInFront(timeout: SampleApp.elementTimeout, after: title)
        } else {
            try center.reply("upgraded", in: root, placeholder: SystemLabels.legacyReplyPlaceholder)
            try sample.activate()
        }
        let response = "#1 notificationId=\(SampleNotification.scheduledId) actionId=\(actionId)"
        try screen.waitForHostValue("the responses", response) { try sample.hostEvent() }
        try screen.expectDelivered(librarySequence: 0, hostEvent: response, hostPresented: presented, at: "after \(title)")
        XCTAssertEqual(try sample.lastEventLaunch(), "-")
        try screen.expectNoFurtherDelivery(librarySequence: 0, hostEvent: response, hostPresented: presented)
    }
}
