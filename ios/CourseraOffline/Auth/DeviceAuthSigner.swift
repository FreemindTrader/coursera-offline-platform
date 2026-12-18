import Foundation
import CryptoKit

/// Signs server nonces with the paired device's ECDSA P-256 private key.
///
/// Port of `android/.../data/auth/DeviceAuthSigner.kt`. The server verifies with
/// `cryptography` (`ec.ECDSA(SHA256)`), which expects the same DER signature
/// encoding that Java's `SHA256withECDSA` produces — CryptoKit's
/// `derRepresentation` produces exactly that ASN.1 encoding.
enum DeviceAuthSigner {
    enum SignerError: LocalizedError {
        case badKeyPem
        var errorDescription: String? { "Could not load the paired private key" }
    }

    /// Returns the nonce signed with the PKCS#8 private key, base64-encoded (DER).
    static func sign(privateKeyPem: String, nonce: String) throws -> String {
        let key = try loadPrivateKey(privateKeyPem)
        let signature = try key.signature(for: Data(nonce.utf8))
        return signature.derRepresentation.base64EncodedString()
    }

    static func loadPrivateKey(_ privateKeyPem: String) throws -> P256.Signing.PrivateKey {
        let body = privateKeyPem
            .replacingOccurrences(of: "-----BEGIN PRIVATE KEY-----", with: "")
            .replacingOccurrences(of: "-----END PRIVATE KEY-----", with: "")
            .replacingOccurrences(of: "\r", with: "")
            .replacingOccurrences(of: "\n", with: "")
            .trimmingCharacters(in: .whitespaces)
        guard let der = Data(base64Encoded: body, options: [.ignoreUnknownCharacters]) else {
            throw SignerError.badKeyPem
        }
        // CryptoKit understands PKCS#8 DER for P-256 private keys; the manual
        // x9.63 conversion is the fallback for stricter encodings.
        if let key = try? P256.Signing.PrivateKey(derRepresentation: der) {
            return key
        }
        return try P256.Signing.PrivateKey(x963Representation: pkcs8ToSec1(der))
    }

    /// Converts a PKCS#8 EC private key DER (what the server transfers) to the
    /// x9.63 representation CryptoKit accepts (`privateKey || publicPoint`),
    /// avoiding a dependency on Security-framework SecKey roundtrips.
    ///
    /// PKCS#8: SEQUENCE { INTEGER 0, SEQUENCE { OID, NULL },
    ///           OCTET STRING { SEQUENCE { INTEGER 1, OCTET STRING d,
    ///                                      [1] BIT STRING pub } } }
    static func pkcs8ToSec1(_ der: Data) -> Data {
        var i = 0
        func peekTag() -> UInt8? { i < der.count ? der[i] : nil }
        func readLength() -> Int {
            let first = Int(der[i]); i += 1
            if first & 0x80 == 0 { return first }
            let count = first & 0x7F
            var value = 0
            for _ in 0..<count where i < der.count {
                value = value << 8 | Int(der[i]); i += 1
            }
            return value
        }
        func skipField() { // skips {tag, length, value}
            i += 1
            let len = readLength()
            i += len
        }

        guard peekTag() == 0x30 else { return der } // outer SEQUENCE
        i += 1
        _ = readLength()
        skipField() // INTEGER version (0)
        skipField() // AlgorithmIdentifier SEQUENCE
        guard peekTag() == 0x04 else { return der } // OCTET STRING wrapper
        i += 1
        let octetLen = readLength()
        guard i + octetLen <= der.count else { return der }
        let sec1 = der.subdata(in: i..<(i + octetLen))

        // Inner RFC5915 SECG key: SEQUENCE { INTEGER 1, OCTET STRING d, [1] BIT STRING pub }
        var j = 0
        func peekTag2() -> UInt8? { j < sec1.count ? sec1[j] : nil }
        func readLength2() -> Int {
            let first = Int(sec1[j]); j += 1
            if first & 0x80 == 0 { return first }
            let count = first & 0x7F
            var value = 0
            for _ in 0..<count where j < sec1.count {
                value = value << 8 | Int(sec1[j]); j += 1
            }
            return value
        }
        func skipField2() {
            j += 1
            let len = readLength2()
            j += len
        }
        guard peekTag2() == 0x30 else { return sec1 }
        j += 1
        _ = readLength2()
        skipField2() // INTEGER 1
        guard peekTag2() == 0x04 else { return sec1 }
        j += 1
        let dLen = readLength2()
        guard j + dLen <= sec1.count else { return sec1 }
        var x963 = sec1.subdata(in: j..<(j + dLen))
        j += dLen
        if peekTag2() == 0xA1 {
            j += 1
            let a1Len = readLength2()
            guard j + a1Len <= sec1.count else { return x963 }
            let content = sec1.subdata(in: j..<(j + a1Len))
            // BIT STRING: 0x03, length, 0x00 unused bits, uncompressed point.
            if content.count > 2, content[0] == 0x03 {
                x963.append(content.subdata(in: 2..<content.count))
            }
        }
        return x963
    }
}
