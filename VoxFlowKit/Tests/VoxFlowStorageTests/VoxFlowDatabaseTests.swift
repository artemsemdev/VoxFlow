import Foundation
import GRDB
import Testing
import VoxFlowTestSupport
@testable import VoxFlowStorage

@Suite("VoxFlowDatabase")
struct VoxFlowDatabaseTests {
    @Test("opening a v1-only database file adds the v2 tables")
    func migratesFromV1() throws {
        let directory = TemporaryDirectory()
        let url = directory.file("voxflow.sqlite")
        let rawQueue = try makeV1Queue(at: url)
        defer { try? rawQueue.close() }

        let database = try VoxFlowDatabase(url: url)
        defer {
            do { try database.queue.close() } catch { Issue.record("database queue close failed: \(error)") }
        }
        let tableNames: [String] = try database.queue.read { db in
            try String.fetchAll(db, sql: "SELECT name FROM sqlite_master WHERE type = 'table'")
        }
        #expect(tableNames.contains("dictations"))
        #expect(tableNames.contains("dictionary"))
        #expect(tableNames.contains("snippets"))
        #expect(tableNames.contains("app_style_overrides"))
        let annotationColumn: Int = try database.queue.read { db in
            try Int.fetchOne(db, sql: "SELECT COUNT(*) FROM pragma_table_info('dictations') WHERE name = 'annotations'") ?? 0
        }
        #expect(annotationColumn == 1)
    }

    @Test("a failed v2 migration rolls back and the original v1 history survives a repaired upgrade")
    func failedMigrationPreservesV1History() throws {
        let directory = TemporaryDirectory()
        let url = directory.file("voxflow.sqlite")
        let raw = try makeV1Queue(at: url)
        let original = Data("synthetic previous-version history".utf8)
        try raw.write { db in
            try db.execute(sql: """
                INSERT INTO dictations (created_at, duration, words, encrypted, text, raw_text)
                VALUES (1, 1, 3, 0, ?, ?)
                """, arguments: [original, original])
            // v2 creates dictionary before snippets. The conflict must roll back both schema
            // changes and its migration marker as one transaction.
            try db.execute(sql: "CREATE TABLE snippets (conflict TEXT)")
        }
        #expect(throws: DatabaseError.self) { _ = try VoxFlowDatabase(url: url) }
        try raw.read { db in
            let text = try Data.fetchOne(db, sql: "SELECT text FROM dictations")
            let migrations = try Int.fetchOne(db, sql: "SELECT COUNT(*) FROM grdb_migrations")
            let dictionaryTables = try Int.fetchOne(db, sql: "SELECT COUNT(*) FROM sqlite_master WHERE name = 'dictionary'")
            #expect(text == original)
            #expect(migrations == 1)
            #expect(dictionaryTables == 0)
        }
        try raw.write { db in try db.execute(sql: "DROP TABLE snippets") }
        try raw.close()

        for _ in 0..<2 {
            let database = try VoxFlowDatabase(url: url)
            let history = try DictationStore(database: database, keyProvider: nil)
            #expect(try history.fetch(limit: 10).map(\.text) == [String(decoding: original, as: UTF8.self)])
        }
    }

    @Test("an active writer lock preserves history and allows a later retry")
    func databaseLockPreservesHistory() throws {
        let directory = TemporaryDirectory()
        let url = directory.file("voxflow.sqlite")
        let store = try DictationStore(databaseURL: url, keyProvider: nil)
        _ = try store.insert(draft("previous dictation"))
        let writer = try DatabaseQueue(path: url.path)
        try writer.writeWithoutTransaction { db in
            try db.inTransaction(.immediate) {
                #expect { try store.insert(draft("retry dictation")) } throws: { error in
                    (error as? DatabaseError)?.resultCode == .SQLITE_BUSY
                }
                return .rollback
            }
        }
        #expect(try store.fetch(limit: 10).map(\.text) == ["previous dictation"])
        _ = try store.insert(draft("retry dictation"))
        #expect(try store.fetch(limit: 10).map(\.text) == ["retry dictation", "previous dictation"])
    }

    @Test("a full SQLite store preserves prior rows and recovers after capacity is restored")
    func storageExhaustionPreservesHistory() throws {
        let directory = TemporaryDirectory()
        let database = try VoxFlowDatabase(url: directory.file("voxflow.sqlite"))
        let store = try DictationStore(database: database, keyProvider: nil)
        _ = try store.insert(draft("previous dictation"))
        let originalLimit = try database.queue.writeWithoutTransaction { db in
            let allowed = try #require(try Int.fetchOne(db, sql: "PRAGMA max_page_count"))
            let pageCount = try #require(try Int.fetchOne(db, sql: "PRAGMA page_count"))
            try db.execute(sql: "PRAGMA max_page_count = \(pageCount)")
            return allowed
        }
        let large = draft(String(repeating: "synthetic dictation ", count: 10_000))
        #expect { try store.insert(large) } throws: { error in
            (error as? DatabaseError)?.resultCode == .SQLITE_FULL
        }
        #expect(try store.fetch(limit: 10).map(\.text) == ["previous dictation"])

        try database.queue.writeWithoutTransaction { db in
            try db.execute(sql: "PRAGMA max_page_count = \(originalLimit)")
        }
        _ = try store.insert(large)
        #expect(try store.fetch(limit: 10).map(\.text) == [large.text, "previous dictation"])
    }

    private func draft(_ text: String) -> DictationDraft {
        DictationDraft(text: text, rawText: text, appName: nil, style: nil, language: "en",
                       duration: 1, createdAt: Date(timeIntervalSince1970: 1))
    }

    private func makeV1Queue(at url: URL) throws -> DatabaseQueue {
        let rawQueue = try DatabaseQueue(path: url.path)
        var v1Only = DatabaseMigrator()
        v1Only.registerMigration("v1") { db in
            try db.execute(sql: """
                CREATE TABLE dictations (
                  id INTEGER PRIMARY KEY AUTOINCREMENT, created_at DOUBLE NOT NULL, app_name TEXT, style TEXT, language TEXT,
                  duration DOUBLE NOT NULL, words INTEGER NOT NULL, encrypted BOOLEAN NOT NULL, text BLOB NOT NULL, raw_text BLOB NOT NULL);
                CREATE INDEX dictations_created_at ON dictations(created_at);
                """)
        }
        try v1Only.migrate(rawQueue)

        return rawQueue
    }

    @Test("inMemory creates a fresh database with all tables")
    func inMemoryCreatesTables() throws {
        let database = try VoxFlowDatabase.inMemory()
        let tableNames: [String] = try database.queue.read { db in
            try String.fetchAll(db, sql: "SELECT name FROM sqlite_master WHERE type = 'table'")
        }
        #expect(tableNames.contains("dictations"))
        #expect(tableNames.contains("dictionary"))
        #expect(tableNames.contains("snippets"))
        #expect(tableNames.contains("app_style_overrides"))
    }
}
