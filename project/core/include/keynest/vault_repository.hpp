#pragma once

#include "keynest/vault_header.hpp"

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <span>
#include <string>
#include <vector>

namespace keynest {

struct VaultFileData {
    VaultHeader header{};
    std::vector<std::uint8_t> ciphertext_with_tag;
    HeaderStatus header_status = HeaderStatus::Ok;
};

/// Интерфейс файлового репозитория хранилищ .knv и резервных копий (013-class-unlock, ADR-0005).
class IVaultRepository {
public:
    virtual ~IVaultRepository() = default;

    virtual bool read_file(const std::filesystem::path& path, VaultFileData& out) const = 0;
    virtual bool write_atomic(const std::filesystem::path& path, std::span<const std::uint8_t> data) = 0;
    virtual std::vector<std::filesystem::path> list_backups(const std::filesystem::path& backup_dir,
                                                            const std::string& stem) const = 0;
};

/// Реализация IVaultRepository поверх локальной ФС, AtomicFileWriter и BackupManager.
class FileVaultRepository final : public IVaultRepository {
public:
    explicit FileVaultRepository(std::size_t backup_limit = 10);

    bool read_file(const std::filesystem::path& path, VaultFileData& out) const override;
    bool write_atomic(const std::filesystem::path& path, std::span<const std::uint8_t> data) override;
    std::vector<std::filesystem::path> list_backups(const std::filesystem::path& backup_dir,
                                                    const std::string& stem) const override;

    std::size_t backup_limit() const noexcept { return backup_limit_; }

private:
    std::size_t backup_limit_;
};

}  // namespace keynest
