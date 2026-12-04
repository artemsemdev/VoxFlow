import Foundation
import VoxFlowCore
import VoxFlowFiles

/// Acquires scopes from the original URLs before an asynchronous duration check or queue add.
struct FileInputAccess: Sendable {
    private let start: @Sendable (URL) -> Bool
    private let stop: @Sendable (URL) -> Void

    init(start: @escaping @Sendable (URL) -> Bool = { $0.startAccessingSecurityScopedResource() },
         stop: @escaping @Sendable (URL) -> Void = { $0.stopAccessingSecurityScopedResource() }) {
        self.start = start
        self.stop = stop
    }

    func acquire(_ selected: [URL]) -> [URL: FileInputLease] {
        var leases: [URL: FileInputLease] = [:]
        for url in selected where SupportedAudio.isSupported(url) {
            let path = url.standardizedFileURL
            guard leases[path] == nil, start(url) else { continue }
            leases[path] = FileInputLease { [stop] in stop(url) }
        }
        return leases
    }
}
