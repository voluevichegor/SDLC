#pragma once

#include <string_view>

namespace keynest {

enum class StrengthLevel { Weak, Medium, Good, VeryHigh };

struct StrengthResult {
    double bits = 0.0;
    StrengthLevel level = StrengthLevel::Weak;
};

/// Детерминированная оценка стойкости пароля (REQ-FUNC-012).
class StrengthEvaluator {
public:
    static StrengthResult evaluate(std::string_view password);
    static StrengthLevel classify(double bits) noexcept;
};

}  // namespace keynest
