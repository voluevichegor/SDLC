#include "keynest/backoff_policy.hpp"

#include <algorithm>

namespace keynest {

std::uint32_t BackoffPolicy::record_failure() noexcept {
    ++failed_attempts_;
    return delay_for_attempts(failed_attempts_);
}

void BackoffPolicy::record_success() noexcept {
    failed_attempts_ = 0;
}

std::uint32_t BackoffPolicy::delay_for_attempts(std::uint32_t attempts) noexcept {
    if (attempts < 3) {
        return 0;
    }
    const std::uint32_t shift = std::min<std::uint32_t>(attempts - 2, 5);
    const std::uint32_t delay = 1u << shift;  // 3->2, 4->4, 5->8, 6->16, 7+->32->30
    return std::min<std::uint32_t>(delay, 30u);
}

}  // namespace keynest
