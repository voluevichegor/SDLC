#include "keynest/strength_evaluator.hpp"

#include <algorithm>
#include <array>
#include <cctype>
#include <cmath>
#include <string>

namespace keynest {

namespace {
constexpr std::array<std::string_view, 10> kCommonPasswords = {
    "123456", "password", "12345678", "qwerty", "123456789",
    "12345", "111111", "admin", "letmein", "welcome",
};

std::string to_lower_ascii(std::string_view sv) {
    std::string s(sv);
    for (char& c : s) {
        c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    }
    return s;
}
}  // namespace

StrengthLevel StrengthEvaluator::classify(double bits) noexcept {
    if (bits < 40.0) return StrengthLevel::Weak;
    if (bits < 60.0) return StrengthLevel::Medium;
    if (bits < 80.0) return StrengthLevel::Good;
    return StrengthLevel::VeryHigh;
}

StrengthResult StrengthEvaluator::evaluate(std::string_view password) {
    if (password.empty()) {
        return {0.0, StrengthLevel::Weak};
    }
    const std::string low = to_lower_ascii(password);
    for (auto common : kCommonPasswords) {
        if (low == common) {
            return {12.0, StrengthLevel::Weak};
        }
    }

    bool has_lower = false, has_upper = false, has_digit = false, has_sym = false;
    for (unsigned char c : password) {
        if (std::islower(c)) has_lower = true;
        else if (std::isupper(c)) has_upper = true;
        else if (std::isdigit(c)) has_digit = true;
        else has_sym = true;
    }

    int alphabet = 0;
    if (has_lower) alphabet += 26;
    if (has_upper) alphabet += 26;
    if (has_digit) alphabet += 10;
    if (has_sym) alphabet += 32;
    if (alphabet == 0) alphabet = 1;

    double bits = static_cast<double>(password.size()) * std::log2(static_cast<double>(alphabet));
    // Штраф за простые клавиатурные последовательности
    if (low.find("qwerty") != std::string::npos || low.find("12345") != std::string::npos) {
        bits = std::min(bits * 0.5, 35.0);
    }
    return {bits, classify(bits)};
}

}  // namespace keynest
