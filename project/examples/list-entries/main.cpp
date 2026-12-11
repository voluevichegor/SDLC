#include "keynest/vault_header.hpp"
#include "keynest/vault_model.hpp"

#include <fstream>
#include <iostream>
#include <iterator>
#include <vector>

/// Консольная утилита поверх публичного интерфейса keynest-core (REQ-REUSE-001).
int main(int argc, char** argv) {
    if (argc < 2) {
        std::cout << "KeyNest CLI (итерация 1) — проверка заголовка KNV1\n"
                  << "Использование: list_entries <файл.knv>\n";
        return 0;
    }

    std::ifstream ifs(argv[1], std::ios::binary);
    if (!ifs) {
        std::cerr << "Ошибка: не удалось открыть файл " << argv[1] << "\n";
        return 1;
    }
    std::vector<std::uint8_t> raw((std::istreambuf_iterator<char>(ifs)),
                                  std::istreambuf_iterator<char>());
    keynest::VaultHeader header{};
    const auto status = keynest::VaultHeader::parse(raw, header);
    if (status != keynest::HeaderStatus::Ok) {
        std::cerr << "Файл не является корректным хранилищем KNV1\n";
        return 2;
    }
    std::cout << "Формат KNV1 v" << header.format_version
              << ", Argon2id: " << header.argon2_mem_kib << " KiB / "
              << header.argon2_ops << " ops, keyfile="
              << (header.requires_keyfile() ? "yes" : "no") << "\n";
    return 0;
}
