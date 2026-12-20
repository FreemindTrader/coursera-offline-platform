import XCTest
import CryptoKit
@testable import CourseraOffline

/// Roundtrip proof for the device-auth wire format: the app signs the nonce with
/// the ECDSA P-256 private key (DER signature, matching Java `SHA256withECDSA`);
/// the verifier uses the matching public key. Port of android
/// DeviceAuthSignerTest.kt, using CryptoKit instead of java.security.
final class DeviceAuthSignerTests: XCTestCase {

    /// Generates a P-256 key and wraps its PKCS#8 DER in a server-style PEM
    /// (the server transfers exactly this format during LAN pairing).
    private func makePem() -> (pem: String, key: P256.Signing.PrivateKey) {
        let key = P256.Signing.PrivateKey()
        let der = key.derRepresentation // PKCS#8 for private keys
        let body = der.base64EncodedString(options: [.lineLength64Characters])
        let pem = "-----BEGIN PRIVATE KEY-----\n\(body)\n-----END PRIVATE KEY-----\n"
        return (pem, key)
    }

    func testSignsNonceVerifiableWithTheMatchingPublicKey() throws {
        let (pem, key) = makePem()
        let nonce = String(repeating: "a3f", count: 64).prefix(64)
        let signatureB64 = try DeviceAuthSigner.sign(privateKeyPem: pem, nonce: String(nonce))

        let signature = try P256.Signing.ECDSASignature(
            derRepresentation: Data(base64Encoded: signatureB64)!)
        let payload = Data(String(nonce).utf8)
        XCTAssertTrue(key.publicKey.isValidSignature(signature, for: payload))
    }

    func testSignatureChangesWithTheMessage() throws {
        let (pem, _) = makePem()
        let s1 = try DeviceAuthSigner.sign(privateKeyPem: pem, nonce: "nonce-1")
        let s2 = try DeviceAuthSigner.sign(privateKeyPem: pem, nonce: "nonce-2")
        XCTAssertNotEqual(s1, s2)
    }

    func testRejectsTamperedNonce() throws {
        let (pem, key) = makePem()
        let signatureB64 = try DeviceAuthSigner.sign(privateKeyPem: pem, nonce: "original-nonce")
        let signature = try P256.Signing.ECDSASignature(
            derRepresentation: Data(base64Encoded: signatureB64)!)
        XCTAssertFalse(key.publicKey.isValidSignature(
            signature, for: Data("tampered-nonce".utf8)))
    }

    func testParsesPemWithCrlfAndSurroundingWhitespace() throws {
        let (pem, key) = makePem()
        let rawPem = pem.replacingOccurrences(of: "\n", with: "\r\n")
        let nonce = "crlf-tolerance-nonce"
        let signatureB64 = try DeviceAuthSigner.sign(privateKeyPem: rawPem, nonce: nonce)
        let signature = try P256.Signing.ECDSASignature(
            derRepresentation: Data(base64Encoded: signatureB64)!)
        XCTAssertTrue(key.publicKey.isValidSignature(signature, for: Data(nonce.utf8)))
    }

    /// The manual PKCS#8 → x9.63 conversion must reproduce the same key so the
    /// fallback path stays functional.
    func testPkcs8ConversionReproducesTheKey() throws {
        let (pem, key) = makePem()
        let loaded = try DeviceAuthSigner.loadPrivateKey(pem)
        XCTAssertEqual(loaded.publicKey.x963Representation,
                       key.publicKey.x963Representation)
        XCTAssertEqual(loaded.rawRepresentation, key.rawRepresentation)
    }
}
