#pragma once

#include <array>
#include <cstdint>
#include <span>
#include <vector>

namespace keynest {

inline constexpr std::array<std::uint8_t, 4> kVaultMagic{'K', 'N', 'V', '1'};
inline constexpr std::uint16_t kCurrentFormatVersion = 1;
inline constexpr std::uint16_t kFlagKeyfile = 0x0001;
inline constexpr std::size_t kHeaderSizeBytes = 56;  // 4 + 2 + 2 + 4 + 4 + 16 + 24

enum class HeaderStatus {
    Ok,
    Truncated,
    InvalidMagic,
    UnsupportedVersion,
    WeakKdfParams,
};

/// Открытый бинарный заголовок файла .knv (передаётся в AEAD как AAD, REQ-INT-003-2, ADR-0003).
struct VaultHeader {
    std::uint16_t format_version = kCurrentFormatVersion;
    std::uint16_t flags = 0;
    std::uint32_t argon2_mem_kib = 65536;  // >= 64 MiB (REQ-SEC-001)
    std::uint32_t argon2_ops = 3;          // >= 3 итераций (REQ-SEC-001)
    std::array<std::uint8_t, 16> salt{};
    std::array<std::uint8_t, 24> nonce{};

    bool requires_keyfile() const noexcept { return (flags & kFlagKeyfile) != 0; }
    void set_keyfile_required(bool enabled) noexcept {
        if (enabled) {
            flags |= kFlagKeyfile;
        } else {
            flags &= static_cast<std::uint16_t>(~kFlagKeyfile);
        }
    }

    std::vector<std::uint8_t> serialize() const;
    static HeaderStatus parse(std::span<const std::uint8_t> raw, VaultHeader& out);
};

}  // namespace keynest
