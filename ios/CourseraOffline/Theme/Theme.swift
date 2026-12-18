import SwiftUI

/// Netflix-style dark palette ported 1:1 from `android/.../ui/theme/Theme.kt`.
/// Dark-first design: the palette is dark even in light system mode.
enum AppTheme {
    static let primary = Color(red: 0xE5 / 255.0, green: 0x09 / 255.0, blue: 0x14 / 255.0)      // 0xFFE50914
    static let secondary = Color(red: 0x5C / 255.0, green: 0x7C / 255.0, blue: 0xFA / 255.0)    // 0xFF5C7CFA
    static let background = Color(red: 0x0B / 255.0, green: 0x0F / 255.0, blue: 0x19 / 255.0)   // 0xFF0B0F19
    static let onBackground = Color(red: 0xE5 / 255.0, green: 0xE9 / 255.0, blue: 0xF0 / 255.0) // 0xFFE5E9F0
    static let surface = Color(red: 0x14 / 255.0, green: 0x1A / 255.0, blue: 0x26 / 255.0)      // 0xFF141A26
    static let onSurface = Color(red: 0xE5 / 255.0, green: 0xE9 / 255.0, blue: 0xF0 / 255.0)    // 0xFFE5E9F0
    static let surfaceVariant = Color(red: 0x1D / 255.0, green: 0x27 / 255.0, blue: 0x35 / 255.0) // 0xFF1D2735
    static let onSurfaceVariant = Color(red: 0xA8 / 255.0, green: 0xB3 / 255.0, blue: 0xC4 / 255.0) // 0xFFA8B3C4
    /// Accent green used for progress meters on cards.
    static let progressGreen = Color(red: 0x10 / 255.0, green: 0xB9 / 255.0, blue: 0x81 / 255.0) // 0xFF10B981
    static let error = Color(red: 0xF2 / 255.0, green: 0x6B / 255.0, blue: 0x6B / 255.0)
}

/// Shared helpers ported from `android/.../ui/Common.kt`.
func formatPercent(_ value: Double) -> String {
    "\(Int(value))%"
}

struct ErrorBanner: View {
    let message: String

    var body: some View {
        if !message.isEmpty {
            Text(message)
                .font(.caption)
                .foregroundColor(AppTheme.error)
                .padding(.vertical, 4)
        }
    }
}
