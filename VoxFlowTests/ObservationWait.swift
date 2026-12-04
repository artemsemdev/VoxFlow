import Observation

/// Observe consumer state and buffer a change that arrives before iteration starts.
@MainActor
func waitForObservation(_ condition: @escaping @MainActor () -> Bool) async {
    while !Task.isCancelled {
        let (changes, continuation) = AsyncStream<Void>.makeStream(bufferingPolicy: .bufferingNewest(1))
        let satisfied = withObservationTracking(condition, onChange: {
            continuation.yield(())
            continuation.finish()
        })
        if satisfied {
            continuation.finish()
            return
        }
        for await _ in changes { break }
    }
}
