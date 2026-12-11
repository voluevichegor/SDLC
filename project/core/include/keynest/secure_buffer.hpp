#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>
#include <span>
#include <string_view>
#include <utility>
#include <vector>

namespace keynest {

inline void secure_zero(void* ptr, std::size_t len) noexcept {
    if (!ptr || len == 0) {
        return;
    }
    volatile std::uint8_t* p = static_cast<volatile std::uint8_t*>(ptr);
    while (len--) {
        *p++ = 0;
    }
}

/// RAII-буфер для ключей и мастер-паролей (REQ-SEC-003, ADR-0004).
/// Гарантирует затирание памяти при разрушении или сбросе, запрещает копирование.
class SecureBuffer {
public:
    SecureBuffer() = default;

    explicit SecureBuffer(std::size_t size) : data_(size, 0) {}

    explicit SecureBuffer(std::string_view sv)
        : data_(sv.begin(), sv.end()) {}

    SecureBuffer(const SecureBuffer&) = delete;
    SecureBuffer& operator=(const SecureBuffer&) = delete;

    SecureBuffer(SecureBuffer&& other) noexcept : data_(std::move(other.data_)) {
        other.clear();
    }

    SecureBuffer& operator=(SecureBuffer&& other) noexcept {
        if (this != &other) {
            clear();
            data_ = std::move(other.data_);
            other.clear();
        }
        return *this;
    }

    ~SecureBuffer() { clear(); }

    void clear() noexcept {
        if (!data_.empty()) {
            secure_zero(data_.data(), data_.size());
            data_.clear();
        }
    }

    std::size_t size() const noexcept { return data_.size(); }
    bool empty() const noexcept { return data_.empty(); }
    std::uint8_t* data() noexcept { return data_.data(); }
    const std::uint8_t* data() const noexcept { return data_.data(); }
    std::span<const std::uint8_t> bytes() const noexcept { return data_; }

private:
    std::vector<std::uint8_t> data_;
};

}  // namespace keynest
