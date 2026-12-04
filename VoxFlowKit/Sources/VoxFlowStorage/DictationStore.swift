import Foundation
import GRDB
import VoxFlowCore

/// Home page stats (design MW-01, ruling 1): `count`/`words`/`duration` of dictations since a cutoff.
public struct DictationStats: Sendable, Equatable {
    public var count: Int
    public var words: Int
    public var duration: TimeInterval
    public init(count: Int, words: Int, duration: TimeInterval) {
        self.count = count
        self.words = words
        self.duration = duration
    }
}

/// One bucket of `DictationStore.wordsPerDay` — a local calendar day and its word total (0 when
/// there was no dictation that day).
public struct DayWords: Sendable, Equatable {
    public var date: Date
    public var words: Int
    public init(date: Date, words: Int) {
        self.date = date
        self.words = words
    }
}

/// History on SQLite (design §5). `keyProvider == nil` stores plaintext (Privacy toggle off).
///
/// Synchronous and blocking: every call does SQLite I/O, and `search`/`fetch` additionally run
/// AES-GCM over every candidate row, all on the calling thread. Call this off the main actor.
public final class DictationStore: Sendable {
    // The database wrapper coordinates fixture lifetime release after its queue closes.
    private let database: VoxFlowDatabase
    private let queue: DatabaseQueue
    private let cipher: DictationCipher?

    public static var defaultURL: URL { VoxFlowDatabase.defaultURL }

    /// M3: how far back `streak(endingAt:calendar:)` looks. The unbounded query used to pull every
    /// row ever written into memory on every `refresh()` (every Home navigation and every history
    /// change) just to test for a break in the last few days' worth of dictations. A genuine streak
    /// longer than this many consecutive days is effectively unreachable, so capping the lookback
    /// trades that edge case for a query that can never grow with the whole table's history.
    public static let streakLookbackDays = 400

    public convenience init(databaseURL: URL, keyProvider: (any HistoryKeyProviding)?) throws {
        try self.init(database: VoxFlowDatabase(url: databaseURL), keyProvider: keyProvider)
    }

    public convenience init(inMemoryWith keyProvider: (any HistoryKeyProviding)?) throws {
        try self.init(database: VoxFlowDatabase.inMemory(), keyProvider: keyProvider)
    }

    public init(database: VoxFlowDatabase, keyProvider: (any HistoryKeyProviding)?) throws {
        self.database = database
        self.queue = database.queue
        if let keyProvider {
            let historyKey = try keyProvider.historyKey()
            let candidate = DictationCipher(key: historyKey.key)
            try queue.read { db in
                // A persisted replacement is no longer marked new on the next launch. Existing
                // ciphertext must authenticate before enabling history or starting retention.
                let rows = try Row.fetchCursor(db, sql: "SELECT text, raw_text FROM dictations WHERE encrypted = 1 ORDER BY id DESC")
                guard var row = try rows.next() else { return }
                guard !historyKey.isNewlyCreated else { throw StorageError.keyLost }
                while true {
                    let text: Data = row["text"]
                    let raw: Data = row["raw_text"]
                    if (try? candidate.open(text)) != nil || (try? candidate.open(raw)) != nil { return }
                    guard let next = try rows.next() else { throw StorageError.keyLost }
                    row = next
                }
            }
            cipher = candidate
        } else {
            cipher = nil
        }
    }

    @discardableResult
    public func insert(_ draft: DictationDraft) throws -> DictationRecord {
        let words = DictationRecord.wordCount(draft.text)
        let text = try encode(draft.text), raw = try encode(draft.rawText)
        let annotations = try encodeAnnotations(draft.annotations, rawText: draft.rawText)
        let id: Int64 = try queue.write { db in
            try db.execute(sql: "INSERT INTO dictations (created_at, app_name, style, language, duration, words, encrypted, text, raw_text, annotations) VALUES (?,?,?,?,?,?,?,?,?,?)",
                           arguments: [draft.createdAt.timeIntervalSince1970, draft.appName, draft.style, draft.language,
                                       draft.duration, words, cipher != nil, text, raw, annotations])
            return db.lastInsertedRowID
        }
        return DictationRecord(id: id, text: draft.text, rawText: draft.rawText, appName: draft.appName, style: draft.style,
                               language: draft.language, duration: draft.duration, words: words, createdAt: draft.createdAt,
                               annotations: draft.annotations)
    }

    /// Never throws because of a single row: a row that can't be decoded comes back with
    /// `isUnreadable = true` and empty text instead of failing the whole list (see `record(from:)`).
    public func fetch(limit: Int) throws -> [DictationRecord] {
        try queue.read { db in try Row.fetchAll(db, sql: "SELECT * FROM dictations ORDER BY created_at DESC, id DESC LIMIT ?", arguments: [limit]) }
            .map(record(from:))
    }

    /// Case-insensitive substring match over decrypted text and raw transcript; blank query returns
    /// everything readable. Unreadable rows (see `fetch`) are skipped — there's no text to match.
    public func search(_ query: String) throws -> [DictationRecord] {
        let needle = query.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        let all = try fetch(limit: Int.max)
        guard !needle.isEmpty else { return all }                 // a blank query lists everything, unreadable rows included
        return all.filter { !$0.isUnreadable }.filter { $0.text.lowercased().contains(needle) || $0.rawText.lowercased().contains(needle) }
    }

    public func count() throws -> Int { try queue.read { try Int.fetchOne($0, sql: "SELECT COUNT(*) FROM dictations") ?? 0 } }

    /// Home page "Words today" / "Dictations" / "Speaking pace" (design ruling 1). `words`/`duration`
    /// are plain columns (unlike `text`/`raw_text`), so an unreadable/encrypted row still counts.
    public func stats(since: Date) throws -> DictationStats {
        try queue.read { db in
            guard let row = try Row.fetchOne(db, sql: """
                SELECT COUNT(*) AS count, COALESCE(SUM(words), 0) AS words, COALESCE(SUM(duration), 0) AS duration
                FROM dictations WHERE created_at >= ?
                """, arguments: [since.timeIntervalSince1970]) else {
                return DictationStats(count: 0, words: 0, duration: 0)
            }
            return DictationStats(count: row["count"], words: row["words"], duration: row["duration"])
        }
    }

    /// "This week" chart (design ruling 1): exactly `days` entries, oldest first, zero-filled,
    /// bucketed by `calendar`'s local day — the last entry is `endingAt`'s day.
    public func wordsPerDay(days: Int, endingAt: Date, calendar: Calendar) throws -> [DayWords] {
        guard days > 0 else { return [] }
        let endDay = calendar.startOfDay(for: endingAt)
        guard let startDay = calendar.date(byAdding: .day, value: -(days - 1), to: endDay),
              let rangeEnd = calendar.date(byAdding: .day, value: 1, to: endDay) else { return [] }
        let rows = try queue.read { db in
            try Row.fetchAll(db, sql: "SELECT created_at, words FROM dictations WHERE created_at >= ? AND created_at < ?",
                             arguments: [startDay.timeIntervalSince1970, rangeEnd.timeIntervalSince1970])
        }
        var buckets: [Date: Int] = [:]
        for row in rows {
            let day = calendar.startOfDay(for: Date(timeIntervalSince1970: row["created_at"]))
            buckets[day, default: 0] += (row["words"] as Int)
        }
        return (0..<days).compactMap { offset in
            calendar.date(byAdding: .day, value: offset, to: startDay).map { DayWords(date: $0, words: buckets[$0] ?? 0) }
        }
    }

    /// Consecutive local calendar days ending at `endingAt`'s day with at least one dictation; 0 when
    /// there's none today (design ruling 1 — "12-day streak", hidden when 0).
    public func streak(endingAt: Date, calendar: Calendar) throws -> Int {
        let today = calendar.startOfDay(for: endingAt)
        guard let rangeEnd = calendar.date(byAdding: .day, value: 1, to: today) else { return 0 }
        // M3: bounded to `streakLookbackDays` — see that constant's doc comment.
        let rangeStart = calendar.date(byAdding: .day, value: -Self.streakLookbackDays, to: today) ?? .distantPast
        let timestamps = try queue.read { db in
            try Double.fetchAll(db, sql: "SELECT created_at FROM dictations WHERE created_at >= ? AND created_at < ?",
                                arguments: [rangeStart.timeIntervalSince1970, rangeEnd.timeIntervalSince1970])
        }
        let daysWithDictation = Set(timestamps.map { calendar.startOfDay(for: Date(timeIntervalSince1970: $0)) })
        var streak = 0
        var day = today
        while daysWithDictation.contains(day) {
            streak += 1
            guard let previous = calendar.date(byAdding: .day, value: -1, to: day) else { break }
            day = previous
        }
        return streak
    }

    /// Inline correction: preserve style and the original transcript while recomputing word count.
    public func updateText(id: Int64, text: String) throws -> DictationRecord? {
        try update(id: id, text: text, style: nil, removedFillerSpans: nil)
    }

    public func updateStyled(id: Int64, text: String, style: String) throws -> DictationRecord? {
        try update(id: id, text: text, style: style, removedFillerSpans: nil)
    }

    public func updateStyled(id: Int64, text: String, style: String,
                             removedFillerSpans: [RawTextSpan]) throws -> DictationRecord? {
        try update(id: id, text: text, style: style, removedFillerSpans: removedFillerSpans)
    }

    /// Replaces inserted text and optionally its style, recomputing `words`; `raw_text` and
    /// `created_at` are semantically untouched — `created_at` is never written, and `raw_text` keeps
    /// its original *content*, but its on-disk *encoding* is re-sealed alongside `text` under this
    /// store's current cipher (fix round 1, C1). `encrypted` is a single flag covering both columns
    /// (`record(from:)` decodes both with the one flag) — re-stamping it while leaving `raw_text`
    /// encoded under the row's old flag would desync the two and blank the row. Returns nil when the
    /// row no longer exists, or exists but this store can't currently decode it (encrypted with no
    /// cipher available): re-styling a row we can't read would silently destroy it rather than
    /// update it, so this leaves it byte-for-byte untouched instead.
    private func update(id: Int64, text: String, style: String?,
                        removedFillerSpans: [RawTextSpan]?) throws -> DictationRecord? {
        let words = DictationRecord.wordCount(text)
        return try queue.write { db in
            guard let row = try Row.fetchOne(db, sql: "SELECT * FROM dictations WHERE id = ?", arguments: [id]) else { return nil }
            let existing = self.record(from: row)
            guard !existing.isUnreadable else { return nil }
            let annotations = DictationAnnotations(removedFillerSpans: removedFillerSpans,
                                                   wordConfidences: existing.annotations?.wordConfidences)
            guard annotations.validated(for: existing.rawText) != nil else { throw StorageError.corruptRow }
            let encodedText = try self.encode(text)
            let encodedRaw = try self.encode(existing.rawText)
            let encodedAnnotations = try self.encodeAnnotations(annotations, rawText: existing.rawText)
            try db.execute(sql: "UPDATE dictations SET text = ?, raw_text = ?, style = ?, words = ?, encrypted = ?, annotations = ? WHERE id = ?",
                           arguments: [encodedText, encodedRaw, style ?? existing.style, words, self.cipher != nil,
                                       encodedAnnotations, id])
            return try Row.fetchOne(db, sql: "SELECT * FROM dictations WHERE id = ?", arguments: [id]).map(self.record(from:))
        }
    }

    public func delete(id: Int64) throws { try queue.write { try $0.execute(sql: "DELETE FROM dictations WHERE id = ?", arguments: [id]) } }
    public func deleteAll() throws { try queue.write { try $0.execute(sql: "DELETE FROM dictations") } }

    @discardableResult
    public func deleteOlderThan(_ cutoff: Date) throws -> Int {
        try queue.write { db in
            try db.execute(sql: "DELETE FROM dictations WHERE created_at < ?", arguments: [cutoff.timeIntervalSince1970])
            return db.changesCount
        }
    }

    func textColumnForTesting(id: Int64) throws -> Data? {
        try queue.read { try Data.fetchOne($0, sql: "SELECT text FROM dictations WHERE id = ?", arguments: [id]) }
    }

    private func encode(_ text: String) throws -> Data { try cipher?.seal(text) ?? Data(text.utf8) }

    private func encodeAnnotations(_ annotations: DictationAnnotations?, rawText: String) throws -> Data? {
        guard let annotations else { return nil }
        guard annotations.validated(for: rawText) != nil else { throw StorageError.corruptRow }
        guard annotations.removedFillerSpans != nil || annotations.wordConfidences != nil else { return nil }
        return try JSONEncoder().encode(annotations)
    }

    /// Per-row, never throwing: an encrypted row with no cipher available, or one whose `cipher.open`
    /// fails, comes back with empty text and `isUnreadable = true` rather than taking down the whole
    /// `fetch`/`search` call (C1) — the ordinary result of switching "Encrypt history at rest" off, or
    /// of a lost key (I2), must not turn History into a permanent error screen.
    private func record(from row: Row) -> DictationRecord {
        let encrypted: Bool = row["encrypted"]
        func decode(_ column: String) -> String? {
            let data: Data = row[column]
            if encrypted {
                guard let cipher else { return nil }
                return try? cipher.open(data)
            }
            return String(data: data, encoding: .utf8)
        }
        let text = decode("text"), rawText = decode("raw_text")
        let readable = text != nil && rawText != nil
        let annotationData: Data? = row["annotations"]
        let annotations: DictationAnnotations?
        if readable, let annotationData,
           let decoded = try? JSONDecoder().decode(DictationAnnotations.self, from: annotationData) {
            annotations = decoded.validated(for: rawText!)
        } else {
            annotations = nil
        }
        return DictationRecord(id: row["id"], text: readable ? text! : "", rawText: readable ? rawText! : "", appName: row["app_name"],
                               style: row["style"], language: row["language"], duration: row["duration"], words: row["words"],
                               createdAt: Date(timeIntervalSince1970: row["created_at"]), isUnreadable: !readable,
                               annotations: annotations)
    }
}
