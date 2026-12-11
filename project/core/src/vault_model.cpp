#include "keynest/vault_model.hpp"

#include <algorithm>
#include <cctype>

namespace keynest {

void Entry::update_password(const std::string& new_password, std::int64_t current_day) {
    if (new_password == password) {
        return;
    }
    if (!password.empty()) {
        history.push_back(PasswordHistoryItem{password, password_changed_day});
        if (history.size() > kMaxHistory) {
            history.erase(history.begin());
        }
    }
    password = new_password;
    password_changed_day = current_day;
}

std::string normalize_search_text(const std::string& utf8) {
    std::string out;
    out.reserve(utf8.size());
    for (std::size_t i = 0; i < utf8.size(); ++i) {
        const unsigned char c = static_cast<unsigned char>(utf8[i]);
        if (c < 0x80) {
            out.push_back(static_cast<char>(std::tolower(c)));
            continue;
        }
        // Кириллица UTF-8: А-Я (D0 90..AF) -> а-я, Ё (D0 81) и ё (D1 91) -> е (D0 B5)
        if (i + 1 < utf8.size()) {
            const unsigned char c2 = static_cast<unsigned char>(utf8[i + 1]);
            if ((c == 0xD0 && c2 == 0x81) || (c == 0xD1 && c2 == 0x91)) {
                out.push_back(static_cast<char>(0xD0));
                out.push_back(static_cast<char>(0xB5));  // е
                ++i;
                continue;
            }
            if (c == 0xD0 && c2 >= 0x90 && c2 <= 0x9F) {
                out.push_back(static_cast<char>(0xD0));
                out.push_back(static_cast<char>(c2 + 0x20));
                ++i;
                continue;
            }
            if (c == 0xD0 && c2 >= 0xA0 && c2 <= 0xAF) {
                out.push_back(static_cast<char>(0xD1));
                out.push_back(static_cast<char>(c2 - 0x20));
                ++i;
                continue;
            }
        }
        out.push_back(static_cast<char>(c));
    }
    return out;
}

bool VaultModel::add_entry(Entry entry) {
    if (entry.title.empty()) {
        return false;  // Обязательно поле «Название» (REQ-FUNC-004-2)
    }
    entries_.push_back(std::move(entry));
    return true;
}

std::vector<const Entry*> VaultModel::search(const std::string& query) const {
    const std::string needle = normalize_search_text(query);
    std::vector<const Entry*> res;
    for (const auto& e : entries_) {
        if (e.trashed_day.has_value()) {
            continue;  // Корзина исключается из обычного поиска (REQ-FUNC-005-2)
        }
        if (needle.empty()) {
            res.push_back(&e);
            continue;
        }
        // Поиск только по названию, логину, URL и тегам (не по паролю — REQ-FUNC-007)
        bool match = normalize_search_text(e.title).find(needle) != std::string::npos ||
                     normalize_search_text(e.username).find(needle) != std::string::npos ||
                     normalize_search_text(e.url).find(needle) != std::string::npos;
        if (!match) {
            for (const auto& tag : e.tags) {
                if (normalize_search_text(tag).find(needle) != std::string::npos) {
                    match = true;
                    break;
                }
            }
        }
        if (match) {
            res.push_back(&e);
        }
    }
    return res;
}

std::size_t VaultModel::purge_expired_trash(std::int64_t current_day, std::int64_t max_days) {
    const auto old_size = entries_.size();
    entries_.erase(
        std::remove_if(entries_.begin(), entries_.end(),
                       [&](const Entry& e) {
                           return e.trashed_day.has_value() &&
                                  (current_day - *e.trashed_day) > max_days;
                       }),
        entries_.end());
    return old_size - entries_.size();
}

}  // namespace keynest
