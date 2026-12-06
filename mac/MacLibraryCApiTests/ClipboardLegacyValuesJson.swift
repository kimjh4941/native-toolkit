//
//  ClipboardLegacyValuesJson.swift
//  MacLibraryCApiTests
//

import Foundation
import MacLibrary

/// The 1.x bridge's encoder of `detect_values`, to compare the C ABI's JSON with (C ABI design part 2, 6.1, MP2-9: the
/// golden is made by comparing each field with the 1.x bridge's result; TB-3〜TB-5 review B-2). The bridge was removed
/// in 2.0.0 (D-2; out of the build since D-22), so its encoder is copied here as it is at the tag 1.14.0:
/// `mac/UnityMacPlugin/UnityMacPlugin/Clipboard/UnityMacClipboardJsonParser.swift` (git blob
/// f48d8ea9c9ce255fa869fb3dc6c612bc59c5884e, unchanged until the removal): `ClipboardJson.DetectedValuesJson`, the
/// parser's `encode`, `dateStyle` and `encodeDetectedValues`. Only the names and the log line differ; nothing of the
/// form is changed. Do not edit it to follow the C ABI: it stands for what 1.x gave.
enum LegacyClipboardValuesJson {
    // MARK: - ClipboardJson.DetectedValuesJson (copied)

    struct DetectedValuesJson: Codable {
        struct Link: Codable { let matchedString: String; let url: String }
        struct PhoneNumber: Codable {
            let matchedString: String; let phoneNumber: String; let label: String?
            enum CodingKeys: String, CodingKey { case matchedString, phoneNumber, label }
            func encode(to encoder: any Encoder) throws {
                var c = encoder.container(keyedBy: CodingKeys.self)
                try c.encode(matchedString, forKey: .matchedString)
                try c.encode(phoneNumber, forKey: .phoneNumber)
                try c.encode(label, forKey: .label)
            }
        }
        struct EmailAddress: Codable {
            let matchedString: String; let emailAddress: String; let label: String?
            enum CodingKeys: String, CodingKey { case matchedString, emailAddress, label }
            func encode(to encoder: any Encoder) throws {
                var c = encoder.container(keyedBy: CodingKeys.self)
                try c.encode(matchedString, forKey: .matchedString)
                try c.encode(emailAddress, forKey: .emailAddress)
                try c.encode(label, forKey: .label)
            }
        }
        struct PostalAddress: Codable {
            let matchedString: String
            let street: String?; let city: String?; let state: String?
            let postalCode: String?; let country: String?
            enum CodingKeys: String, CodingKey {
                case matchedString, street, city, state, postalCode, country
            }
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
        struct CalendarEvent: Codable {
            let matchedString: String; let isAllDay: Bool
            let startDate: String?; let startTimeZoneIdentifier: String?
            let endDate: String?; let endTimeZoneIdentifier: String?
            enum CodingKeys: String, CodingKey {
                case matchedString, isAllDay, startDate, startTimeZoneIdentifier,
                     endDate, endTimeZoneIdentifier
            }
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
        struct ShipmentTracking: Codable {
            let matchedString: String; let carrier: String; let trackingNumber: String
        }
        struct FlightNumber: Codable {
            let matchedString: String; let airline: String; let flightNumber: String
        }
        struct MoneyAmount: Codable {
            let matchedString: String; let currencyCode: String; let amount: Double
        }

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
            case patterns, probableWebURL, probableWebSearch, number, links, phoneNumbers,
                 emailAddresses, postalAddresses, calendarEvents, shipmentTrackingNumbers,
                 flightNumbers, moneyAmounts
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

    // MARK: - UnityMacClipboardJsonParser (copied)

    private static let dateStyle = Date.ISO8601FormatStyle(timeZone: TimeZone(identifier: "UTC")!)

    private static func encode<T: Encodable>(_ value: T) -> String? {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        guard let data = try? encoder.encode(value) else { return nil }
        return String(data: data, encoding: .utf8)
    }

    static func encodeDetectedValues(_ values: ClipboardDetectedValues) -> String? {
        return encode(DetectedValuesJson(
            patterns: values.patterns.map(\.rawValue).sorted(),
            probableWebURL: values.probableWebURL,
            probableWebSearch: values.probableWebSearch,
            number: values.number,
            links: values.links.map { .init(matchedString: $0.matchedString, url: $0.url) },
            phoneNumbers: values.phoneNumbers.map {
                .init(matchedString: $0.matchedString, phoneNumber: $0.phoneNumber, label: $0.label)
            },
            emailAddresses: values.emailAddresses.map {
                .init(matchedString: $0.matchedString, emailAddress: $0.emailAddress, label: $0.label)
            },
            postalAddresses: values.postalAddresses.map {
                .init(matchedString: $0.matchedString, street: $0.street, city: $0.city,
                      state: $0.state, postalCode: $0.postalCode, country: $0.country)
            },
            calendarEvents: values.calendarEvents.map {
                .init(matchedString: $0.matchedString, isAllDay: $0.isAllDay,
                      startDate: $0.startDate.map { $0.formatted(Self.dateStyle) },
                      startTimeZoneIdentifier: $0.startTimeZoneIdentifier,
                      endDate: $0.endDate.map { $0.formatted(Self.dateStyle) },
                      endTimeZoneIdentifier: $0.endTimeZoneIdentifier)
            },
            shipmentTrackingNumbers: values.shipmentTrackingNumbers.map {
                .init(matchedString: $0.matchedString, carrier: $0.carrier,
                      trackingNumber: $0.trackingNumber)
            },
            flightNumbers: values.flightNumbers.map {
                .init(matchedString: $0.matchedString, airline: $0.airline,
                      flightNumber: $0.flightNumber)
            },
            moneyAmounts: values.moneyAmounts.map {
                .init(matchedString: $0.matchedString, currencyCode: $0.currencyCode,
                      amount: $0.amount)
            }))
    }
}
