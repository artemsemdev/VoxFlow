import Foundation
import Synchronization
import Testing
@testable import VoxFlow

@Suite("Selected file access lifetime")
struct FileInputAccessTests {
    @Test func balancesIndependentScopesForTheSameFile() {
        let acquired = Mutex(0), released = Mutex(0)
        let granted = URL(fileURLWithPath: "/tmp/granted.aiff")
        let ordinary = URL(fileURLWithPath: "/tmp/ordinary.aiff")
        let access = FileInputAccess(start: { url in
            acquired.withLock { $0 += 1 }; return url == granted
        }, stop: { url in
            #expect(url == granted); released.withLock { $0 += 1 }
        })
        var first = access.acquire([granted, ordinary, granted])
        var second = access.acquire([granted])
        #expect(first.count == 1)
        #expect(second.count == 1)
        #expect(acquired.withLock { $0 } == 3)
        #expect(released.withLock { $0 } == 0)
        first.removeAll()
        #expect(released.withLock { $0 } == 1)
        second.removeAll()
        #expect(released.withLock { $0 } == 2)
    }
}
