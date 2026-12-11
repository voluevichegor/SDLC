#include "keynest/profile_store.hpp"
#include "keynest/atomic_writer.hpp"

#include <cctype>
#include <fstream>
#include <sstream>
#include <vector>

namespace keynest {

FileProfileStore::FileProfileStore(std::filesystem::path profile_dir)
    : profile_dir_(std::move(profile_dir)) {}

std::filesystem::path FileProfileStore::state_path(const std::string& vault_id) const {
    std::string safe;
    safe.reserve(vault_id.size());
    for (unsigned char ch : vault_id) {
        if (std::isalnum(ch) || ch == '-' || ch == '_') {
            safe.push_back(static_cast<char>(ch));
        } else {
            safe.push_back('_');
        }
    }
    if (safe.empty()) {
        safe = "default";
    }
    return profile_dir_ / ("profile_" + safe + ".ini");
}

AppProfileState FileProfileStore::load_state(const std::string& vault_id) const {
    AppProfileState state{};
    std::ifstream ifs(state_path(vault_id));
    if (!ifs) {
        return state;
    }
    std::string line;
    while (std::getline(ifs, line)) {
        const auto eq = line.find('=');
        if (eq == std::string::npos) {
            continue;
        }
        const std::string key = line.substr(0, eq);
        const std::string val = line.substr(eq + 1);
        try {
            if (key == "failed_attempts") {
                const auto parsed = std::stoull(val);
                state.failed_attempts = static_cast<std::uint32_t>(parsed);
            } else if (key == "locked_until_sec") {
                state.locked_until_sec = std::stoll(val);
            }
        } catch (...) {
            // Повреждённая строка профиля игнорируется безопасно.
        }
    }
    return state;
}

bool FileProfileStore::save_state(const std::string& vault_id, const AppProfileState& state) {
    std::ostringstream oss;
    oss << "failed_attempts=" << state.failed_attempts << "\n"
        << "locked_until_sec=" << state.locked_until_sec << "\n";
    const std::string text = oss.str();
    std::vector<std::uint8_t> bytes(text.begin(), text.end());
    return AtomicFileWriter::write_atomic(state_path(vault_id), bytes);
}

}  // namespace keynest
