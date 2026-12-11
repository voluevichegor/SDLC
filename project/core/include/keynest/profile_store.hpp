#pragma once

#include <cstdint>
#include <filesystem>
#include <string>

namespace keynest {

/// Персистентное состояние защиты от перебора в профиле ОС (SDD v0.4+, REQ-SEC-006).
struct AppProfileState {
    std::uint32_t failed_attempts = 0;
    std::int64_t locked_until_sec = 0;
};

/// Интерфейс хранилища состояния профиля ОС (013-class-unlock, ADR-0009).
class IProfileStore {
public:
    virtual ~IProfileStore() = default;

    virtual AppProfileState load_state(const std::string& vault_id) const = 0;
    virtual bool save_state(const std::string& vault_id, const AppProfileState& state) = 0;
};

/// Файловая реализация IProfileStore (хранит INI-файл состояния в каталоге профиля ОС).
class FileProfileStore final : public IProfileStore {
public:
    explicit FileProfileStore(std::filesystem::path profile_dir);

    AppProfileState load_state(const std::string& vault_id) const override;
    bool save_state(const std::string& vault_id, const AppProfileState& state) override;

private:
    std::filesystem::path state_path(const std::string& vault_id) const;

    std::filesystem::path profile_dir_;
};

}  // namespace keynest
