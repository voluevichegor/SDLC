#include "keynest/vault_header.hpp"

#include <algorithm>
#include <cstring>

namespace keynest {

namespace {
void write_u16_le(std::vector<std::uint8_t>& buf, std::uint16_t v) {
    buf.push_back(static_cast<std::uint8_t>(v & 0xFFu));
    buf.push_back(static_cast<std::uint8_t>((v >> 8u) & 0xFFu));
}

void write_u32_le(std::vector<std::uint8_t>& buf, std::uint32_t v) {
    buf.push_back(static_cast<std::uint8_t>(v & 0xFFu));
    buf.push_back(static_cast<std::uint8_t>((v >> 8u) & 0xFFu));
    buf.push_back(static_cast<std::uint8_t>((v >> 16u) & 0xFFu));
    buf.push_back(static_cast<std::uint8_t>((v >> 24u) & 0xFFu));
}

std::uint16_t read_u16_le(const std::uint8_t* p) {
    return static_cast<std::uint16_t>(p[0]) |
           static_cast<std::uint16_t>(static_cast<std::uint16_t>(p[1]) << 8u);
}

std::uint32_t read_u32_le(const std::uint8_t* p) {
    return static_cast<std::uint32_t>(p[0]) |
           (static_cast<std::uint32_t>(p[1]) << 8u) |
           (static_cast<std::uint32_t>(p[2]) << 16u) |
           (static_cast<std::uint32_t>(p[3]) << 24u);
}
}  // namespace

std::vector<std::uint8_t> VaultHeader::serialize() const {
    std::vector<std::uint8_t> out;
    out.reserve(kHeaderSizeBytes);
    out.insert(out.end(), kVaultMagic.begin(), kVaultMagic.end());
    write_u16_le(out, format_version);
    write_u16_le(out, flags);
    write_u32_le(out, argon2_mem_kib);
    write_u32_le(out, argon2_ops);
    out.insert(out.end(), salt.begin(), salt.end());
    out.insert(out.end(), nonce.begin(), nonce.end());
    return out;
}

HeaderStatus VaultHeader::parse(std::span<const std::uint8_t> raw, VaultHeader& out) {
    if (raw.size() < kHeaderSizeBytes) {
        return HeaderStatus::Truncated;
    }
    if (!std::equal(kVaultMagic.begin(), kVaultMagic.end(), raw.begin())) {
        return HeaderStatus::InvalidMagic;
    }
    VaultHeader parsed{};
    parsed.format_version = read_u16_le(raw.data() + 4);
    if (parsed.format_version == 0 || parsed.format_version > kCurrentFormatVersion) {
        return HeaderStatus::UnsupportedVersion;
    }
    parsed.flags = read_u16_le(raw.data() + 6);
    parsed.argon2_mem_kib = read_u32_le(raw.data() + 8);
    parsed.argon2_ops = read_u32_le(raw.data() + 12);
    if (parsed.argon2_mem_kib < 65536 || parsed.argon2_ops < 3) {
        return HeaderStatus::WeakKdfParams;
    }
    std::copy_n(raw.data() + 16, parsed.salt.size(), parsed.salt.begin());
    std::copy_n(raw.data() + 32, parsed.nonce.size(), parsed.nonce.begin());
    out = parsed;
    return HeaderStatus::Ok;
}

}  // namespace keynest
