#pragma once

#include "keynest/crypto_provider.hpp"
#include "keynest/logger.hpp"
#include "keynest/profile_store.hpp"
#include "keynest/secure_buffer.hpp"
#include "keynest/vault_repository.hpp"

#include <cstdint>
#include <filesystem>
#include <span>
#include <string>
#include <vector>

namespace keynest {

enum class UnlockStatus {
    Ok,
    FileNotFound,
    LockedOut,
    KeyfileRequired,
    WrongPassword,
    Corrupted,
};

struct UnlockRequest {
    std::filesystem::path vault_path;
    std::filesystem::path backup_dir;
    std::string vault_id;
    SecureBuffer master_password;
    std::vector<std::uint8_t> keyfile_bytes;
    bool has_keyfile = false;
    std::int64_t now_sec = 0;
};

struct UnlockResult {
    UnlockStatus status = UnlockStatus::Corrupted;
    std::vector<std::uint8_t> plaintext;
    std::uint32_t lockout_remaining_sec = 0;
    std::uint32_t failed_attempts = 0;
    std::vector<std::filesystem::path> available_backups;
};

/// Сервис-оркестратор сценария разблокировки хранилища UC02 (013-class-unlock, ADR-0009).
class UnlockService {
public:
    UnlockService(ICryptoProvider& crypto,
                  IVaultRepository& repo,
                  IProfileStore& profile,
                  RotatingLogger& logger);

    UnlockResult unlock(const UnlockRequest& req);

    bool create_vault(const std::filesystem::path& vault_path,
                      const SecureBuffer& master_password,
                      std::span<const std::uint8_t> keyfile_bytes,
                      bool require_keyfile,
                      std::span<const std::uint8_t> plaintext);

    std::uint32_t remaining_lockout_sec(const std::string& vault_id, std::int64_t now_sec) const;

private:
    ICryptoProvider& crypto_;
    IVaultRepository& repo_;
    IProfileStore& profile_;
    RotatingLogger& logger_;
};

}  // namespace keynest
