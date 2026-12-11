#pragma once

#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <span>
#include <string>
#include <vector>

namespace keynest {

/// Атомарная запись файла хранилища (.tmp -> замена) и ротация резервных копий (REQ-REL-001, REQ-FUNC-019, ADR-0005).
class AtomicFileWriter {
public:
    static bool write_atomic(const std::filesystem::path& target,
                             std::span<const std::uint8_t> payload,
                             std::string* error_out = nullptr);
};

class BackupManager {
public:
    static std::filesystem::path create_backup(const std::filesystem::path& vault_path,
                                               const std::filesystem::path& backup_dir,
                                               const std::string& timestamp_tag,
                                               std::size_t max_keep = 10);

    static std::vector<std::filesystem::path> list_backups(const std::filesystem::path& backup_dir,
                                                           const std::string& vault_stem);
};

}  // namespace keynest
