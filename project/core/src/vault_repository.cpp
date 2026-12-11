#include "keynest/vault_repository.hpp"
#include "keynest/atomic_writer.hpp"

#include <fstream>
#include <iterator>

namespace keynest {

FileVaultRepository::FileVaultRepository(std::size_t backup_limit)
    : backup_limit_(backup_limit == 0 ? 1 : backup_limit) {}

bool FileVaultRepository::read_file(const std::filesystem::path& path, VaultFileData& out) const {
    out = VaultFileData{};
    std::ifstream ifs(path, std::ios::binary);
    if (!ifs) {
        return false;
    }
    std::vector<std::uint8_t> raw((std::istreambuf_iterator<char>(ifs)), std::istreambuf_iterator<char>());
    out.header_status = VaultHeader::parse(raw, out.header);
    if (out.header_status == HeaderStatus::Ok && raw.size() > kHeaderSizeBytes) {
        out.ciphertext_with_tag.assign(raw.begin() + static_cast<std::ptrdiff_t>(kHeaderSizeBytes), raw.end());
    }
    return true;
}

bool FileVaultRepository::write_atomic(const std::filesystem::path& path, std::span<const std::uint8_t> data) {
    return AtomicFileWriter::write_atomic(path, data);
}

std::vector<std::filesystem::path> FileVaultRepository::list_backups(const std::filesystem::path& backup_dir,
                                                                     const std::string& stem) const {
    return BackupManager::list_backups(backup_dir, stem);
}

}  // namespace keynest
