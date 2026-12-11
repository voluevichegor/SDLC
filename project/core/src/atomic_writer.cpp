#include "keynest/atomic_writer.hpp"

#include <algorithm>
#include <fstream>

namespace keynest {

bool AtomicFileWriter::write_atomic(const std::filesystem::path& target,
                                    std::span<const std::uint8_t> payload,
                                    std::string* error_out) {
    std::error_code ec;
    if (target.has_parent_path()) {
        std::filesystem::create_directories(target.parent_path(), ec);
    }
    auto tmp = target;
    tmp += ".tmp";

    {
        std::ofstream ofs(tmp, std::ios::binary | std::ios::trunc);
        if (!ofs) {
            if (error_out) *error_out = "Не удалось создать временный файл";
            return false;
        }
        if (!payload.empty()) {
            ofs.write(reinterpret_cast<const char*>(payload.data()),
                      static_cast<std::streamsize>(payload.size()));
        }
        ofs.flush();
        if (!ofs.good()) {
            if (error_out) *error_out = "Ошибка записи временного файла";
            return false;
        }
    }

    std::filesystem::rename(tmp, target, ec);
    if (ec) {
        // На Windows std::filesystem::rename поверх существующего файла может требовать удаления
        std::filesystem::remove(target, ec);
        ec.clear();
        std::filesystem::rename(tmp, target, ec);
        if (ec) {
            if (error_out) *error_out = ec.message();
            return false;
        }
    }
    return true;
}

std::filesystem::path BackupManager::create_backup(const std::filesystem::path& vault_path,
                                                   const std::filesystem::path& backup_dir,
                                                   const std::string& timestamp_tag,
                                                   std::size_t max_keep) {
    std::error_code ec;
    if (!std::filesystem::exists(vault_path, ec)) {
        return {};
    }
    std::filesystem::create_directories(backup_dir, ec);
    const std::string stem = vault_path.stem().string();
    const auto dest = backup_dir / (stem + "_" + timestamp_tag + ".knv");
    std::filesystem::copy_file(vault_path, dest, std::filesystem::copy_options::overwrite_existing, ec);
    if (ec) {
        return {};
    }

    const std::size_t keep = std::clamp<std::size_t>(max_keep, 1, 50);
    auto existing = list_backups(backup_dir, stem);
    if (existing.size() > keep) {
        for (std::size_t i = 0; i + keep < existing.size(); ++i) {
            std::filesystem::remove(existing[i], ec);
        }
    }
    return dest;
}

std::vector<std::filesystem::path> BackupManager::list_backups(const std::filesystem::path& backup_dir,
                                                               const std::string& vault_stem) {
    std::vector<std::filesystem::path> result;
    std::error_code ec;
    if (!std::filesystem::exists(backup_dir, ec)) {
        return result;
    }
    const std::string prefix = vault_stem + "_";
    for (const auto& entry : std::filesystem::directory_iterator(backup_dir, ec)) {
        if (!entry.is_regular_file()) continue;
        const auto name = entry.path().filename().string();
        if (name.rfind(prefix, 0) == 0 && entry.path().extension() == ".knv") {
            result.push_back(entry.path());
        }
    }
    std::sort(result.begin(), result.end());
    return result;
}

}  // namespace keynest
