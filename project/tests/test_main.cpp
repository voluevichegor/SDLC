#include "keynest/atomic_writer.hpp"
#include "keynest/backoff_policy.hpp"
#include "keynest/logger.hpp"
#include "keynest/secure_buffer.hpp"
#include "keynest/strength_evaluator.hpp"
#include "keynest/vault_header.hpp"
#include "keynest/vault_model.hpp"

#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <string>
#include <vector>

namespace fs = std::filesystem;

namespace {
int g_passed = 0;
int g_failed = 0;

void expect(bool cond, const char* suite, const char* name) {
    if (cond) {
        ++g_passed;
    } else {
        ++g_failed;
        std::cerr << "[FAIL] " << suite << "::" << name << "\n";
    }
}

fs::path make_temp_dir(const std::string& tag) {
    auto p = fs::temp_directory_path() / ("keynest_test_" + tag);
    std::error_code ec;
    fs::remove_all(p, ec);
    fs::create_directories(p, ec);
    return p;
}

// 1. VaultHeaderTest (6 тестов)
void run_vault_header_tests() {
    keynest::VaultHeader h{};
    h.argon2_mem_kib = 131072;
    h.argon2_ops = 4;
    h.set_keyfile_required(true);
    h.salt[0] = 0xAB;
    h.nonce[23] = 0xCD;

    auto bytes = h.serialize();
    expect(bytes.size() == keynest::kHeaderSizeBytes, "VaultHeaderTest", "SerializedSizeIs56");

    keynest::VaultHeader parsed{};
    expect(keynest::VaultHeader::parse(bytes, parsed) == keynest::HeaderStatus::Ok, "VaultHeaderTest", "RoundTripOk");
    expect(parsed.requires_keyfile() && parsed.argon2_mem_kib == 131072 && parsed.argon2_ops == 4 &&
               parsed.salt[0] == 0xAB && parsed.nonce[23] == 0xCD,
           "VaultHeaderTest", "FieldsPreserved");

    auto bad_magic = bytes;
    bad_magic[0] = 'X';
    expect(keynest::VaultHeader::parse(bad_magic, parsed) == keynest::HeaderStatus::InvalidMagic,
           "VaultHeaderTest", "RejectInvalidMagic");

    auto newer_ver = bytes;
    newer_ver[4] = 2;
    newer_ver[5] = 0;
    expect(keynest::VaultHeader::parse(newer_ver, parsed) == keynest::HeaderStatus::UnsupportedVersion,
           "VaultHeaderTest", "RejectNewerVersion");

    auto weak_kdf = bytes;
    weak_kdf[8] = 1;
    weak_kdf[9] = 0;
    weak_kdf[10] = 0;
    weak_kdf[11] = 0;
    expect(keynest::VaultHeader::parse(weak_kdf, parsed) == keynest::HeaderStatus::WeakKdfParams,
           "VaultHeaderTest", "RejectWeakArgon2Params");
}

// 2. SecureBufferTest (4 теста)
void run_secure_buffer_tests() {
    keynest::SecureBuffer buf("TopSecretMaster!2026");
    expect(buf.size() == 20 && !buf.empty(), "SecureBufferTest", "HoldsSecretBytes");

    std::uint8_t raw[8] = {1, 2, 3, 4, 5, 6, 7, 8};
    keynest::secure_zero(raw, sizeof(raw));
    bool all_zero = true;
    for (auto b : raw) if (b != 0) all_zero = false;
    expect(all_zero, "SecureBufferTest", "SecureZeroWipesMemory");

    keynest::SecureBuffer moved = std::move(buf);
    expect(buf.empty() && moved.size() == 20, "SecureBufferTest", "MoveClearsSource");

    moved.clear();
    expect(moved.empty(), "SecureBufferTest", "ClearEmptiesBuffer");
}

// 3. AtomicWriterTest (5 тестов)
void run_atomic_writer_tests() {
    auto dir = make_temp_dir("atomic");
    auto vault_file = dir / "personal.knv";
    std::vector<std::uint8_t> v1 = {'K', 'N', 'V', '1', 1, 2, 3};
    std::vector<std::uint8_t> v2 = {'K', 'N', 'V', '1', 9, 8, 7, 6};

    expect(keynest::AtomicFileWriter::write_atomic(vault_file, v1), "AtomicWriterTest", "WriteInitialFile");
    expect(fs::exists(vault_file) && !fs::exists(fs::path(vault_file.string() + ".tmp")),
           "AtomicWriterTest", "NoLeftoverTmpFile");
    expect(keynest::AtomicFileWriter::write_atomic(vault_file, v2), "AtomicWriterTest", "OverwriteAtomically");

    auto backup_dir = dir / "backup";
    auto b1 = keynest::BackupManager::create_backup(vault_file, backup_dir, "20261123-100001", 2);
    auto b2 = keynest::BackupManager::create_backup(vault_file, backup_dir, "20261123-100002", 2);
    auto b3 = keynest::BackupManager::create_backup(vault_file, backup_dir, "20261123-100003", 2);
    expect(!b1.empty() && !b2.empty() && !b3.empty(), "AtomicWriterTest", "CreateBackupsOk");

    auto kept = keynest::BackupManager::list_backups(backup_dir, "personal");
    expect(kept.size() == 2 && !fs::exists(b1), "AtomicWriterTest", "RotateBackupsToLimit");

    std::error_code ec;
    fs::remove_all(dir, ec);
}

// 4. BackoffPolicyTest (5 тестов)
void run_backoff_policy_tests() {
    keynest::BackoffPolicy p;
    expect(p.record_failure() == 0 && p.record_failure() == 0, "BackoffPolicyTest", "FirstTwoAttemptsNoDelay");
    expect(p.record_failure() == 2, "BackoffPolicyTest", "ThirdAttemptDelay2s");
    expect(p.record_failure() == 4 && p.record_failure() == 8 && p.record_failure() == 16,
           "BackoffPolicyTest", "ExponentialDoubling");
    expect(p.record_failure() == 30 && p.record_failure() == 30, "BackoffPolicyTest", "CapAt30Seconds");
    p.record_success();
    expect(p.failed_attempts() == 0 && p.record_failure() == 0, "BackoffPolicyTest", "ResetOnSuccess");
}

// 5. VaultModelTest (5 тестов)
void run_vault_model_tests() {
    keynest::VaultModel vm;
    keynest::Entry invalid{};
    expect(!vm.add_entry(invalid), "VaultModelTest", "RejectEntryWithoutTitle");

    keynest::Entry gh{};
    gh.id = "1";
    gh.title = "GitHub Учёба";
    gh.username = "voluevichegor";
    gh.password = "SuperSecretPass99!";
    gh.url = "https://github.com/login";
    gh.tags = {"git", "учёба"};
    for (int i = 1; i <= 12; ++i) {
        gh.update_password("Pass_" + std::to_string(i), i);
    }
    expect(gh.history.size() == keynest::Entry::kMaxHistory, "VaultModelTest", "HistoryCappedAt10");

    vm.add_entry(gh);
    expect(vm.search("учеба").size() == 1, "VaultModelTest", "SearchNormalizesYoAndCase");
    expect(vm.search("Pass_12").empty(), "VaultModelTest", "SearchNeverMatchesPasswords");

    keynest::Entry old_trash{};
    old_trash.id = "2";
    old_trash.title = "Old Service";
    old_trash.trashed_day = 100;
    vm.add_entry(old_trash);
    expect(vm.purge_expired_trash(135, 30) == 1 && vm.entries().size() == 1,
           "VaultModelTest", "PurgeTrashOlderThan30Days");
}

// 6. StrengthAndLoggerTest (5 тестов)
void run_strength_and_logger_tests() {
    expect(keynest::StrengthEvaluator::evaluate("password").level == keynest::StrengthLevel::Weak,
           "StrengthAndLoggerTest", "CommonPasswordIsWeak");
    expect(keynest::StrengthEvaluator::evaluate("qwerty123456").level == keynest::StrengthLevel::Weak,
           "StrengthAndLoggerTest", "KeyboardSequencePenalized");
    auto strong = keynest::StrengthEvaluator::evaluate("q7#Vt9mL!x2RkP4w@zJe");
    expect(strong.level == keynest::StrengthLevel::VeryHigh && strong.bits >= 80.0,
           "StrengthAndLoggerTest", "GeneratedPasswordIsVeryHigh");

    auto dir = make_temp_dir("logs");
    auto log_path = dir / "keynest.log";
    keynest::RotatingLogger logger(log_path, 64, 3);
    logger.register_secret("MyMasterSecret42!");
    logger.log("INFO", "Unlock failed for MyMasterSecret42! on personal.knv");
    logger.log("INFO", "Second long event line to trigger rotation safely");
    logger.log("INFO", "Third long event line after rotation check");

    std::ifstream ifs(log_path);
    std::string content((std::istreambuf_iterator<char>(ifs)), std::istreambuf_iterator<char>());
    expect(content.find("MyMasterSecret42!") == std::string::npos,
           "StrengthAndLoggerTest", "SecretNeverWrittenToLog");
    expect(fs::exists(fs::path(log_path.string() + ".1")),
           "StrengthAndLoggerTest", "LogRotatesWhenExceedingLimit");

    std::error_code ec;
    fs::remove_all(dir, ec);
}
}  // namespace

int main() {
    run_vault_header_tests();
    run_secure_buffer_tests();
    run_atomic_writer_tests();
    run_backoff_policy_tests();
    run_vault_model_tests();
    run_strength_and_logger_tests();

    std::cout << "KeyNest Core Unit Tests: passed=" << g_passed
              << ", failed=" << g_failed << "\n";
    return g_failed == 0 ? 0 : 1;
}
