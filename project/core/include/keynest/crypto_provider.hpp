#pragma once

#include "keynest/secure_buffer.hpp"
#include "keynest/vault_header.hpp"

#include <cstddef>
#include <cstdint>
#include <span>
#include <vector>

namespace keynest {

/// Абстрактный контракт криптографического провайдера (013-class-unlock, ADR-0004, ADR-0009).
class ICryptoProvider {
public:
    virtual ~ICryptoProvider() = default;

    virtual SecureBuffer derive_key(const SecureBuffer& master_password,
                                    std::span<const std::uint8_t> keyfile_bytes,
                                    const VaultHeader& header) const = 0;

    virtual std::vector<std::uint8_t> encrypt_aead(const SecureBuffer& key,
                                                   const VaultHeader& header,
                                                   std::span<const std::uint8_t> plaintext) const = 0;

    virtual bool decrypt_aead(const SecureBuffer& key,
                              const VaultHeader& header,
                              std::span<const std::uint8_t> ciphertext_with_tag,
                              std::vector<std::uint8_t>& plaintext_out) const = 0;
};

/// Портативная реализация контракта ICryptoProvider для итерации 2 и автономного CI.
/// В релизной сборке vcpkg подменяется привязками libsodium (Argon2id + XChaCha20-Poly1305).
class KeyNestCryptoProvider final : public ICryptoProvider {
public:
    static constexpr std::size_t kKeySizeBytes = 32;
    static constexpr std::size_t kTagSizeBytes = 16;

    SecureBuffer derive_key(const SecureBuffer& master_password,
                            std::span<const std::uint8_t> keyfile_bytes,
                            const VaultHeader& header) const override;

    std::vector<std::uint8_t> encrypt_aead(const SecureBuffer& key,
                                           const VaultHeader& header,
                                           std::span<const std::uint8_t> plaintext) const override;

    bool decrypt_aead(const SecureBuffer& key,
                      const VaultHeader& header,
                      std::span<const std::uint8_t> ciphertext_with_tag,
                      std::vector<std::uint8_t>& plaintext_out) const override;
};

}  // namespace keynest
