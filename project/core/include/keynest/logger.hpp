#pragma once

#include <cstddef>
#include <filesystem>
#include <string>
#include <vector>

namespace keynest {

/// Локальный журнал событий с ротацией и запретом записи секретов (REQ-OBS-001, REQ-SEC-008).
class RotatingLogger {
public:
    RotatingLogger(std::filesystem::path log_file,
                   std::size_t max_bytes = 1024 * 1024,
                   std::size_t max_files = 3);

    void register_secret(std::string secret);
    void clear_secrets();
    void log(const std::string& level, const std::string& message);

    static std::string sanitize(std::string text, const std::vector<std::string>& secrets);

private:
    void rotate_if_needed();

    std::filesystem::path log_file_;
    std::size_t max_bytes_;
    std::size_t max_files_;
    std::vector<std::string> secrets_;
};

}  // namespace keynest
