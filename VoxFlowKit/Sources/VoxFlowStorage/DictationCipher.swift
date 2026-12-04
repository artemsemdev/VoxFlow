import CryptoKit
import Foundation

/// AES-GCM per value; the combined box (nonce + ciphertext + tag) is what lands in SQLite.
public struct DictationCipher: Sendable {
    private let key: SymmetricKey
    public init(key: SymmetricKey) { self.key = key }

    public func seal(_ text: String) throws -> Data {
        guard let combined = try AES.GCM.seal(Data(text.utf8), using: key).combined else {
            throw StorageError.corruptRow
        }
        return combined
    }

    public func open(_ data: Data) throws -> String {
        let plain = try AES.GCM.open(AES.GCM.SealedBox(combined: data), using: key)
        guard let text = String(data: plain, encoding: .utf8) else { throw StorageError.corruptRow }
        return text
    }
}

public enum StorageError: Error, Equatable, Sendable {
    case corruptRow
    case keychain(OSStatus)
    case secureEnclaveUnavailable
    /// Existing encrypted history cannot be authenticated with the available key. A Keychain
    /// reset, re-signing or an encryption provider change can leave the original key unavailable.
    case keyLost
    /// A dictionary word / snippet trigger insert collided with an existing row's folded key
    /// (`word_folded` / `trigger_folded`); `existingID` is the row already holding that key.
    case duplicate(existingID: Int64)
}
