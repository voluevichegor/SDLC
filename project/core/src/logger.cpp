#include "keynest/logger.hpp"

#include <fstream>

namespace keynest {

RotatingLogger::RotatingLogger(std::filesystem::path log_file,
                               std::size_t max_bytes,
                               std::size_t max_files)
    : log_file_(std::move(log_file)),
      max_bytes_(max_bytes),
      max_files_(max_files < 1 ? 1 : max_files) {}

void RotatingLogger::register_secret(std::string secret) {
    if (!secret.empty()) {
        secrets_.push_back(std::move(secret));
    }
}

void RotatingLogger::clear_secrets() {
    secrets_.clear();
}

std::string RotatingLogger::sanitize(std::string text, const std::vector<std::string>& secrets) {
    for (const auto& s : secrets) {
        if (s.empty()) continue;
        std::size_t pos = 0;
        while ((pos = text.find(s, pos)) != std::string::npos) {
            text.replace(pos, s.size(), "[REDACTED]");
            pos += 10;
        }
    }
    return text;
}

void RotatingLogger::rotate_if_needed() {
    std::error_code ec;
    if (!std::filesystem::exists(log_file_, ec)) return;
    if (std::filesystem::file_size(log_file_, ec) < max_bytes_) return;

    for (std::size_t i = max_files_ - 1; i > 0; --i) {
        auto src = log_file_;
        if (i > 1) src += "." + std::to_string(i - 1);
        auto dst = log_file_;
        dst += "." + std::to_string(i);
        if (std::filesystem::exists(src, ec)) {
            std::filesystem::remove(dst, ec);
            std::filesystem::rename(src, dst, ec);
        }
    }
}

void RotatingLogger::log(const std::string& level, const std::string& message) {
    std::error_code ec;
    if (log_file_.has_parent_path()) {
        std::filesystem::create_directories(log_file_.parent_path(), ec);
    }
    rotate_if_needed();
    std::ofstream ofs(log_file_, std::ios::app);
    if (!ofs) return;
    ofs << "[" << level << "] " << sanitize(message, secrets_) << "\n";
}

}  // namespace keynest
