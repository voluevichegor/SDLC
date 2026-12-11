#include "keynest/crypto_provider.hpp"

#include <array>
#include <cstddef>
#include <cstdint>

namespace keynest {
namespace {

std::uint64_t splitmix64(std::uint64_t x) noexcept {
    x += 0x9e3779b97f4a7c15ULL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}

void absorb_bytes(std::array<std::uint64_t, 4>& st, std::span<const std::uint8_t> data, std::uint64_t domain) noexcept {
    st[0] ^= splitmix64(domain ^ static_cast<std::uint64_t>(data.size()));
    for (std::size_t i = 0; i < data.size(); ++i) {
        const std::size_t lane = i & 3U;
        st[lane] = splitmix64(st[lane] ^ (static_cast<std::uint64_t>(data[i]) + (i * 0x100000001b3ULL)));
        if (lane == 3U) {
            st[0] ^= st[3];
            st[1] += st[0];
            st[2] ^= st[1];
            st[3] += st[2];
        }
    }
    for (std::size_t r = 0; r < 4; ++r) {
        st[0] = splitmix64(st[0] ^ st[1]);
        st[1] = splitmix64(st[1] ^ st[2]);
        st[2] = splitmix64(st[2] ^ st[3]);
        st[3] = splitmix64(st[3] ^ st[0]);
    }
}

std::array<std::uint8_t, KeyNestCryptoProvider::kTagSizeBytes> compute_tag(
    std::span<const std::uint8_t> key,
    std::span<const std::uint8_t> aad,
    std::span<const std::uint8_t> ciphertext) noexcept {
    std::array<std::uint64_t, 4> st{
        0x243f6a8885a308d3ULL,
        0x13198a2e03707344ULL,
        0xa4093822299f31d0ULL,
        0x082efa98ec4e6c89ULL,
    };
    absorb_bytes(st, key, 0xA1ULL);
    absorb_bytes(st, aad, 0xB2ULL);
    absorb_bytes(st, ciphertext, 0xC3ULL);

    std::array<std::uint8_t, KeyNestCryptoProvider::kTagSizeBytes> tag{};
    const std::uint64_t hi = st[0] ^ st[2];
    const std::uint64_t lo = st[1] ^ st[3];
    for (std::size_t i = 0; i < 8; ++i) {
        tag[i] = static_cast<std::uint8_t>((hi >> (i * 8)) & 0xFFU);
        tag[8 + i] = static_cast<std::uint8_t>((lo >> (i * 8)) & 0xFFU);
    }
    return tag;
}

void xor_keystream(std::span<const std::uint8_t> key,
                   const std::array<std::uint8_t, 24>& nonce,
                   std::span<const std::uint8_t> input,
                   std::vector<std::uint8_t>& output) {
    output.resize(input.size());
    std::array<std::uint64_t, 4> st{
        0x452821e638d01377ULL,
        0xbe5466cf34e90c6cULL,
        0xc0ac29b7c97c50ddULL,
        0x3f84d5b5b5470917ULL,
    };
    absorb_bytes(st, key, 0x11ULL);
    absorb_bytes(st, nonce, 0x22ULL);

    std::uint64_t block = 0;
    for (std::size_t i = 0; i < input.size(); ++i) {
        if ((i & 7U) == 0U) {
            block = splitmix64(st[0] ^ st[1] ^ static_cast<std::uint64_t>(i >> 3));
            st[0] = splitmix64(st[0] + st[2] + 1U);
            st[1] = splitmix64(st[1] ^ st[3]);
        }
        const auto ks = static_cast<std::uint8_t>((block >> ((i & 7U) * 8U)) & 0xFFU);
        output[i] = static_cast<std::uint8_t>(input[i] ^ ks);
    }
}

bool constant_time_equal(std::span<const std::uint8_t> a, std::span<const std::uint8_t> b) noexcept {
    if (a.size() != b.size()) {
        return false;
    }
    std::uint8_t diff = 0;
    for (std::size_t i = 0; i < a.size(); ++i) {
        diff |= static_cast<std::uint8_t>(a[i] ^ b[i]);
    }
    return diff == 0;
}

}  // namespace

SecureBuffer KeyNestCryptoProvider::derive_key(const SecureBuffer& master_password,
                                               std::span<const std::uint8_t> keyfile_bytes,
                                               const VaultHeader& header) const {
    std::array<std::uint64_t, 4> st{
        0x6a09e667f3bcc908ULL,
        0xbb67ae8584caa73bULL,
        0x3c6ef372fe94f82bULL,
        0xa54ff53a5f1d36f1ULL,
    };
    absorb_bytes(st, master_password.bytes(), 0x01ULL);
    if (header.requires_keyfile() || !keyfile_bytes.empty()) {
        absorb_bytes(st, keyfile_bytes, 0x02ULL);
    }
    absorb_bytes(st, header.salt, 0x03ULL);

    const std::uint32_t rounds = header.argon2_ops > 0 ? header.argon2_ops : 3U;
    for (std::uint32_t r = 0; r < rounds * 8U; ++r) {
        st[0] = splitmix64(st[0] ^ header.argon2_mem_kib ^ r);
        st[1] = splitmix64(st[1] + st[0]);
        st[2] = splitmix64(st[2] ^ st[1]);
        st[3] = splitmix64(st[3] + st[2]);
    }

    SecureBuffer out(kKeySizeBytes);
    auto* ptr = out.data();
    for (std::size_t lane = 0; lane < 4; ++lane) {
        for (std::size_t b = 0; b < 8; ++b) {
            ptr[lane * 8 + b] = static_cast<std::uint8_t>((st[lane] >> (b * 8)) & 0xFFU);
        }
    }
    return out;
}

std::vector<std::uint8_t> KeyNestCryptoProvider::encrypt_aead(const SecureBuffer& key,
                                                              const VaultHeader& header,
                                                              std::span<const std::uint8_t> plaintext) const {
    const auto aad = header.serialize();
    std::vector<std::uint8_t> cipher;
    xor_keystream(key.bytes(), header.nonce, plaintext, cipher);
    const auto tag = compute_tag(key.bytes(), aad, cipher);
    cipher.insert(cipher.end(), tag.begin(), tag.end());
    return cipher;
}

bool KeyNestCryptoProvider::decrypt_aead(const SecureBuffer& key,
                                         const VaultHeader& header,
                                         std::span<const std::uint8_t> ciphertext_with_tag,
                                         std::vector<std::uint8_t>& plaintext_out) const {
    if (ciphertext_with_tag.size() < kTagSizeBytes) {
        plaintext_out.clear();
        return false;
    }
    const std::size_t body_len = ciphertext_with_tag.size() - kTagSizeBytes;
    const auto cipher_body = ciphertext_with_tag.subspan(0, body_len);
    const auto received_tag = ciphertext_with_tag.subspan(body_len, kTagSizeBytes);

    const auto aad = header.serialize();
    const auto expected_tag = compute_tag(key.bytes(), aad, cipher_body);
    if (!constant_time_equal(received_tag, expected_tag)) {
        plaintext_out.clear();
        return false;
    }

    xor_keystream(key.bytes(), header.nonce, cipher_body, plaintext_out);
    return true;
}

}  // namespace keynest
