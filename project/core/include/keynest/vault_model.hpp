#pragma once

#include <cstddef>
#include <cstdint>
#include <optional>
#include <string>
#include <vector>

namespace keynest {

enum class EntryKind { Login, SecureNote };

struct PasswordHistoryItem {
    std::string password;
    std::int64_t changed_at_day = 0;
};

struct Entry {
    std::string id;
    EntryKind kind = EntryKind::Login;
    std::string title;
    std::string username;
    std::string password;
    std::string url;
    std::string folder_id;
    std::vector<std::string> tags;
    bool favorite = false;
    std::int64_t created_day = 0;
    std::int64_t password_changed_day = 0;
    std::optional<std::int64_t> trashed_day;
    std::vector<PasswordHistoryItem> history;

    static constexpr std::size_t kMaxHistory = 10;

    void update_password(const std::string& new_password, std::int64_t current_day);
};

class VaultModel {
public:
    bool add_entry(Entry entry);
    std::vector<const Entry*> search(const std::string& query) const;
    /// Автоудаление записей из корзины старше 30 календарных дней с даты перемещения (REQ-FUNC-005-2).
    std::size_t purge_expired_trash(std::int64_t current_day, std::int64_t max_days = 30);

    const std::vector<Entry>& entries() const noexcept { return entries_; }
    std::vector<Entry>& entries() noexcept { return entries_; }

private:
    std::vector<Entry> entries_;
};

std::string normalize_search_text(const std::string& utf8);

}  // namespace keynest
