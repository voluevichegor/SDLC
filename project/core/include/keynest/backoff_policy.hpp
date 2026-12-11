#pragma once

#include <cstdint>

namespace keynest {

/// Политика экспоненциальной задержки при неудачных попытках разблокировки (REQ-SEC-006).
/// После 3-й и каждой следующей ошибки: 2, 4, 8, 16, 30, 30... с.
class BackoffPolicy {
public:
    std::uint32_t record_failure() noexcept;
    void record_success() noexcept;

    std::uint32_t failed_attempts() const noexcept { return failed_attempts_; }
    static std::uint32_t delay_for_attempts(std::uint32_t attempts) noexcept;

private:
    std::uint32_t failed_attempts_ = 0;
};

}  // namespace keynest
