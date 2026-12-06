//
//  ClipboardValuesJson.swift
//  MacLibraryCApi
//

import Foundation
import MacLibrary

/// What `ntk_clipboard_detect_values_async` gives: the JSON of the 1.x bridge (`UnityMacClipboardJsonParser`),
/// whose form is part of the ABI (part 2, 6.1, MP2-9). Every key is always there, absent values as `null` or `[]`,
/// the keys sorted. Keys may be added, never changed. Two differences the C ABI makes: a number that is not finite
/// is `null` (JSON has none), and U+0000 in a text is U+FFFD (part 1, 5.9). The values may be secrets, so only their
/// number is logged.
enum ClipboardValuesJson {
    private static let dateStyle = Date.ISO8601FormatStyle(timeZone: TimeZone(identifier: "UTC") ?? .gmt)

    private struct Link: Encodable { let matchedString: String; let url: String }
    private struct PhoneNumber: Encodable {
        let matchedString: String; let phoneNumber: String; let label: String?
        enum CodingKeys: String, CodingKey { case matchedString, phoneNumber, label }
        func encode(to encoder: any Encoder) throws {
            var c = encoder.container(keyedBy: CodingKeys.self)
            try c.encode(matchedString, forKey: .matchedString)
            try c.encode(phoneNumber, forKey: .phoneNumber)
            try c.encode(label, forKey: .label)
        }
    }
    private struct EmailAddress: Encodable {
        let matchedString: String; let emailAddress: String; let label: String?
        enum CodingKeys: String, CodingKey { case matchedString, emailAddress, label }
        func encode(to encoder: any Encoder) throws {
            var c = encoder.container(keyedBy: CodingKeys.self)
            try c.encode(matchedString, forKey: .matchedString)
            try c.encode(emailAddress, forKey: .emailAddress)
            try c.encode(label, forKey: .label)
        }
    }
    private struct PostalAddress: Encodable {
        let matchedString: String
        let street: String?; let city: String?; let state: String?; let postalCode: String?; let country: String?
        enum CodingKeys: String, CodingKey { case matchedString, street, city, state, postalCode, country }
        func encode(to encoder: any Encoder) throws {
            var c = encoder.container(keyedBy: CodingKeys.self)
            try c.encode(matchedString, forKey: .matchedString)
            try c.encode(street, forKey: .street)
            try c.encode(city, forKey: .city)
            try c.encode(state, forKey: .state)
            try c.encode(postalCode, forKey: .postalCode)
            try c.encode(country, forKey: .country)
        }
    }
    private struct CalendarEvent: Encodable {
        let matchedString: String; let isAllDay: Bool
        let startDate: String?; let startTimeZoneIdentifier: String?
        let endDate: String?; let endTimeZoneIdentifier: String?
        enum CodingKeys: String, CodingKey { case matchedString, isAllDay, startDate, startTimeZoneIdentifier, endDate, endTimeZoneIdentifier }
        func encode(to encoder: any Encoder) throws {
            var c = encoder.container(keyedBy: CodingKeys.self)
            try c.encode(matchedString, forKey: .matchedString)
            try c.encode(isAllDay, forKey: .isAllDay)
            try c.encode(startDate, forKey: .startDate)
            try c.encode(startTimeZoneIdentifier, forKey: .startTimeZoneIdentifier)
            try c.encode(endDate, forKey: .endDate)
            try c.encode(endTimeZoneIdentifier, forKey: .endTimeZoneIdentifier)
        }
    }
    private struct ShipmentTracking: Encodable { let matchedString: String; let carrier: String; let trackingNumber: String }
    private struct FlightNumber: Encodable { let matchedString: String; let airline: String; let flightNumber: String }
    private struct MoneyAmount: Encodable {
        let matchedString: String; let currencyCode: String; let amount: Double?
        enum CodingKeys: String, CodingKey { case matchedString, currencyCode, amount }
        func encode(to encoder: any Encoder) throws {
            var c = encoder.container(keyedBy: CodingKeys.self)
            try c.encode(matchedString, forKey: .matchedString)
            try c.encode(currencyCode, forKey: .currencyCode)
            try c.encode(amount, forKey: .amount)
        }
    }

    private struct Values: Encodable {
        let patterns: [String]
        let probableWebURL: String?
        let probableWebSearch: String?
        let number: Double?
        let links: [Link]
        let phoneNumbers: [PhoneNumber]
        let emailAddresses: [EmailAddress]
        let postalAddresses: [PostalAddress]
        let calendarEvents: [CalendarEvent]
        let shipmentTrackingNumbers: [ShipmentTracking]
        let flightNumbers: [FlightNumber]
        let moneyAmounts: [MoneyAmount]

        enum CodingKeys: String, CodingKey {
            case patterns, probableWebURL, probableWebSearch, number, links, phoneNumbers, emailAddresses, postalAddresses,
                 calendarEvents, shipmentTrackingNumbers, flightNumbers, moneyAmounts
        }

        func encode(to encoder: any Encoder) throws {
            var c = encoder.container(keyedBy: CodingKeys.self)
            try c.encode(patterns, forKey: .patterns)
            try c.encode(probableWebURL, forKey: .probableWebURL)
            try c.encode(probableWebSearch, forKey: .probableWebSearch)
            try c.encode(number, forKey: .number)
            try c.encode(links, forKey: .links)
            try c.encode(phoneNumbers, forKey: .phoneNumbers)
            try c.encode(emailAddresses, forKey: .emailAddresses)
            try c.encode(postalAddresses, forKey: .postalAddresses)
            try c.encode(calendarEvents, forKey: .calendarEvents)
            try c.encode(shipmentTrackingNumbers, forKey: .shipmentTrackingNumbers)
            try c.encode(flightNumbers, forKey: .flightNumbers)
            try c.encode(moneyAmounts, forKey: .moneyAmounts)
        }
    }

    /// Nil only if the encoder refuses, which what is built here does not make it do.
    static func text(of values: ClipboardDetectedValues) -> String? {
        CApiLog.clipboard.debug("[text] patterns: \(values.patterns.count, privacy: .public)")
        let t: (String) -> String = text
        let value = Values(
            patterns: values.patterns.map(\.rawValue).sorted(),
            probableWebURL: values.probableWebURL.map(t),
            probableWebSearch: values.probableWebSearch.map(t),
            number: finite(values.number),
            links: values.links.map { Link(matchedString: t($0.matchedString), url: t($0.url)) },
            phoneNumbers: values.phoneNumbers.map {
                PhoneNumber(matchedString: t($0.matchedString), phoneNumber: t($0.phoneNumber), label: $0.label.map(t))
            },
            emailAddresses: values.emailAddresses.map {
                EmailAddress(matchedString: t($0.matchedString), emailAddress: t($0.emailAddress), label: $0.label.map(t))
            },
            postalAddresses: values.postalAddresses.map {
                PostalAddress(matchedString: t($0.matchedString), street: $0.street.map(t), city: $0.city.map(t), state: $0.state.map(t),
                              postalCode: $0.postalCode.map(t), country: $0.country.map(t))
            },
            calendarEvents: values.calendarEvents.map {
                CalendarEvent(matchedString: t($0.matchedString), isAllDay: $0.isAllDay,
                              startDate: $0.startDate.map { $0.formatted(dateStyle) }, startTimeZoneIdentifier: $0.startTimeZoneIdentifier.map(t),
                              endDate: $0.endDate.map { $0.formatted(dateStyle) }, endTimeZoneIdentifier: $0.endTimeZoneIdentifier.map(t))
            },
            shipmentTrackingNumbers: values.shipmentTrackingNumbers.map {
                ShipmentTracking(matchedString: t($0.matchedString), carrier: t($0.carrier), trackingNumber: t($0.trackingNumber))
            },
            flightNumbers: values.flightNumbers.map {
                FlightNumber(matchedString: t($0.matchedString), airline: t($0.airline), flightNumber: t($0.flightNumber))
            },
            moneyAmounts: values.moneyAmounts.map {
                MoneyAmount(matchedString: t($0.matchedString), currencyCode: t($0.currencyCode), amount: finite($0.amount))
            })
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        guard let data = try? encoder.encode(value) else {
            CApiLog.clipboard.error("[text] not encoded")
            return nil
        }
        return String(decoding: data, as: UTF8.self)
    }

    /// As every text of the C ABI: U+0000 becomes U+FFFD (part 1, 5.9), here before JSON would escape it.
    private static func text(_ value: String) -> String {
        String(decoding: CApiString.outputUTF8(value), as: UTF8.self)
    }

    private static func finite(_ value: Double?) -> Double? {
        guard let value, value.isFinite else { return nil }
        return value
    }
}
