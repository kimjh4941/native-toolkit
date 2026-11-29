//
//  NotificationTrigger.swift
//  MacLibrary
//
//  Created by Kim Jong Hyun on 2026/05/09.
//
import Foundation

/// Specifies when a scheduled notification should fire.
public enum NotificationTrigger: Sendable {
    /// Fire immediately (no trigger).
    case immediate
    /// Fire after `seconds` seconds. Must be >= 1, and >= 60 when repeating. Set `repeats` to
    /// fire repeatedly. See ``isValid``.
    case timeInterval(seconds: TimeInterval, repeats: Bool)
    /// Fire at the specified calendar date components. Set `repeats` for recurrence.
    case calendar(dateComponents: DateComponents, repeats: Bool)
}

extension NotificationTrigger {
    /// Whether the system accepts this trigger. `false` only for the time intervals that make the
    /// system raise an exception, which ends the process: not above 0 (NaN included), or below 60
    /// when repeating (the iOS library's rule; C ABI design part 2, MP2-21). `show`, `update` and
    /// `schedule` report such a trigger as ``NotificationDomainError/invalidTrigger`` and add
    /// nothing. Every other trigger is `true`, also one the system accepts but never fires (a
    /// calendar trigger without components): the calls that succeed today are not changed.
    public var isValid: Bool {
        guard case .timeInterval(let seconds, let repeats) = self else { return true }
        return seconds > 0 && (!repeats || seconds >= 60)
    }
}
